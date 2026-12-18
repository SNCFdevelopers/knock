"""Registry-driven validation, Dockerfile rendering, and content versioning. Pure."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from knock.domain.mirror_policy import TransformStep
from knock.domain.transforms.base import ContextFile, ResolvedResource, ResolvedStep
from knock.domain.transforms.registry import DEFAULT_REGISTRY
from knock.domain.transforms.steps import ROOT_EQUIVALENT, SAFE_USER
from knock.errors import PolicyValidationError, UnsafeSourceUserError

# Which steps each policy list accepts. `transform` is applied to every rebuild; `remediate`
# only to an operation the plan orders remediated (it may re-point sources on a copy-only import,
# and may end with `setUser`, which then applies to a root source only).
STEPS_BY_ROLE: dict[str, frozenset[str]] = {
    "transform": frozenset(
        {
            "injectCA",
            "rewritePackageSources",
            "setTimezone",
            "dropSetuid",
            "setHealthcheck",
            "setLabels",
            "setUser",
            "removePackages",
        }
    ),
    "remediate": frozenset({"upgradePackages", "rewritePackageSources", "setUser"}),
}


def validate_transform_steps(
    steps: Sequence[TransformStep],
    *,
    role: str = "transform",
    preceding: Sequence[TransformStep] = (),
) -> None:
    """Reject a step outside the vocabulary or its list, with malformed params, or out of order.

    `preceding` is what runs before this list in the same build: the resolved transform, for a
    remediation list.
    """
    allowed = STEPS_BY_ROLE[role]
    seen: set[str] = {s.name for s in preceding}
    for step in steps:
        compiler = DEFAULT_REGISTRY.get(step.name)  # PolicyValidationError if unknown
        if step.name not in allowed:
            if step.name == "upgradePackages":
                raise PolicyValidationError(
                    "step 'upgradePackages' is a remediation: declare it under `remediate:`, "
                    "applied only to an operation the reconcile plan orders remediated"
                )
            raise PolicyValidationError(
                f"step {step.name!r} is not allowed under `{role}:`; allowed: {sorted(allowed)}"
            )
        if step.name == "upgradePackages" and "epoch" in step.params:
            raise PolicyValidationError(
                "step 'upgradePackages' takes no `epoch`: the epoch now comes from the "
                "remediation order in the reconcile plan (`remediate: {epoch}`)"
            )
        try:
            compiler.policy_model().model_validate(step.params)
        except ValidationError as e:
            raise PolicyValidationError(
                f"invalid params for transform step {step.name!r}: {e}"
            ) from e
        # The one inter-step rule: an upgrade before the sources are rewritten would fetch
        # from the image's public repositories instead of the mirror.
        if step.name == "upgradePackages" and "rewritePackageSources" not in seen:
            raise PolicyValidationError(
                "step 'upgradePackages' requires 'rewritePackageSources' in the resolved "
                "transform or earlier in the same remediation list"
            )
        # `setUser` ends the build's steps (transform, then remediation): every other
        # instruction runs as root, and the final user is the one the policy names, once.
        if "setUser" in seen:
            raise PolicyValidationError(
                "step 'setUser' must be the last step of the build (transform, then "
                "remediation), declared once"
            )
        seen.add(step.name)


@dataclass(frozen=True)
class SkippedStep:
    """A remediation step left out of an operation's build, and why."""

    name: str
    reason: str
    source_user: str


def without_set_user_on_non_root(
    remediation: list[ResolvedStep], source_user: str
) -> tuple[list[ResolvedStep], list[SkippedStep]]:
    """The remediation to render, and what it leaves out: a final `setUser` on a non-root source.

    Under `remediate:`, `setUser` repairs a source that runs as root; a source that declares
    another user keeps the one its upstream chose.
    """
    if (
        remediation
        and remediation[-1].step.name == "setUser"
        and source_user not in ROOT_EQUIVALENT
    ):
        return remediation[:-1], [SkippedStep("setUser", "source-not-root", source_user)]
    return remediation, []


@dataclass(frozen=True)
class Rendered:
    dockerfile: str
    context_files: tuple[ContextFile, ...]


def _restorable_user(source_user: str) -> str | None:
    """The user to restore after the transform steps, or None when the source is root."""
    if source_user in ROOT_EQUIVALENT:
        return None
    if not SAFE_USER.fullmatch(source_user):
        shown = repr(source_user[:80])
        raise UnsafeSourceUserError(
            f"source image declares user {shown}, which is not a plain name or uid[:gid]; "
            "refusing to render it into a Dockerfile"
        )
    return source_user


def render(
    resolved_steps: Sequence[ResolvedStep], *, source_ref: str, source_user: str = ""
) -> Rendered:
    """Assemble one Dockerfile: FROM <source_ref> + each step's fragment, in policy order.

    `source_user` is the `User` the source image's config declares. Transform steps write to
    system paths, so a non-root source is switched to root for them and restored afterwards;
    the rebuilt image keeps the identity its source declared, unless the list ends with
    `setUser`, whose own USER line then replaces the restore.
    """
    restore = _restorable_user(source_user) if resolved_steps else None
    sets_user = bool(resolved_steps) and resolved_steps[-1].step.name == "setUser"
    lines = [f"FROM {source_ref}"]
    if restore is not None:
        lines.append("USER root")
    context_files: list[ContextFile] = []
    for rs in resolved_steps:
        compiler = DEFAULT_REGISTRY.get(rs.step.name)
        params = compiler.params_model.model_validate(rs.step.params)
        frag = compiler.fragment(params, rs.resources)
        lines.extend(frag.instructions)
        context_files.extend(frag.context_files)
    if restore is not None and not sets_user:
        lines.append(f"USER {restore}")
    return Rendered(dockerfile="\n".join(lines) + "\n", context_files=tuple(context_files))


def render_probe(image_ref: str, command: Sequence[str]) -> str:
    """The probe build: FROM the pushed digest, one exec-form RUN, nothing exported.

    The probe image inherits the rebuilt image's config, so the command runs as its final
    user with no USER line of its own; the exec form is the JSON encoding of `command`.
    """
    return f"FROM {image_ref}\nRUN {json.dumps(list(command))}\n"


def _resource_payload(r: ResolvedResource) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "kind": r.kind,
        "name": r.name,
        "filename": r.filename,
        "content": r.content,
        "apt": r.apt,
        "apk": r.apk,
    }
    # Added only when set: a mirror without a strip path keeps the version it had before
    # these fields existed, so upgrading knock does not rebuild every transformed image.
    if r.apt_strip_path is not None:
        payload["aptStripPath"] = r.apt_strip_path
    if r.apk_strip_path is not None:
        payload["apkStripPath"] = r.apk_strip_path
    return payload


def transform_version(resolved_steps: Sequence[ResolvedStep]) -> str:
    """Content hash of the resolved transform: step names/params + resolved resource data.

    Changes when a step/param changes, the step order changes, or a resolved value
    (cert content, mirror URL) changes. Drives transform-aware change detection.
    """
    payload: list[Any] = [
        [
            rs.step.name,
            rs.step.params,
            [_resource_payload(r) for r in rs.resources],
        ]
        for rs in resolved_steps
    ]
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(blob).hexdigest()
