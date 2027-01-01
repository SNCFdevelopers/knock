"""Pure decision logic for `knock verify` — the read-side gate over knock's referrers.

No I/O, no config, no clock of its own: the use case resolves facts (annotations,
referrers, verified VSAs) and the clock, and passes them in. Two requirements read SLSA
VSAs (#389), each its own kind: `verdict` the ones that rest on a regis report,
`scan-threshold` the ones `knock attach --fail-on` signs. The last one signed of the kind must
say `PASSED`, and its findings be younger than `--max-age` (a VSA has no expiry field: its reader
decides). Dated in the future, it is refused.
It must also name the repository the image is read from: a signature binds a digest, so
without that an admitted image passes for another one it was copied over (ADR 0078).
Without `--require`, a reader checks two things (ADR 0076): knock admitted the image, and the last
verdict still says `PASSED`. Neither replaces the other: a re-judgment has its own signer, who does
not admit.
`exception` reads another statement: a person placed the image despite its verdict (#421). It
says that somebody decided, never that the image is admitted.
"""

from __future__ import annotations

import enum
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from pydantic import BaseModel, ConfigDict, Field

from knock.domain.in_place import is_declared
from knock.domain.placement_exception import PlacementException
from knock.domain.scan.refs import RepositoryPrefix
from knock.domain.verdict import PASSED, ReadVerdict, latest_verdict
from knock.errors import ConfigError


class Requirement(enum.StrEnum):
    stamp = "stamp"
    verdict = "verdict"
    scan_threshold = "scan-threshold"
    sbom = "sbom"
    image_signature = "image-signature"
    exception = "exception"


DEFAULT_REQUIRE = f"{Requirement.image_signature.value},{Requirement.verdict.value}"


class IdentityRemap(BaseModel):
    """A replica, and the name its verdicts were signed under. Same meaning as `remapIdentity` in
    containers-policy.json(5): both are a host, a namespace or a repository."""

    model_config = ConfigDict(extra="forbid")

    prefix: RepositoryPrefix = Field(description="Where images are read, e.g. `mirror.example`.")
    signed_prefix: RepositoryPrefix = Field(
        description="What the verdicts name instead, e.g. `registry.example/prod`."
    )


def accepted_repositories(repository: str, remaps: Sequence[IdentityRemap]) -> tuple[str, ...]:
    """The names a verdict read in `repository` may carry: its own, then the ones it replicates."""
    replicated = (
        remap.signed_prefix + repository.removeprefix(remap.prefix)
        for remap in remaps
        if is_declared(repository, [remap.prefix])
    )
    return (repository, *replicated)


_DURATION_RE = re.compile(r"^(\d+)([dhms])$")
_UNIT = {"d": "days", "h": "hours", "m": "minutes", "s": "seconds"}


def parse_duration(text: str) -> timedelta:
    """`"7d" | "12h" | "30m" | "45s"` -> timedelta. Anything else -> ConfigError."""
    m = _DURATION_RE.match(text)
    if not m:
        raise ConfigError(f"invalid --max-age {text!r}; use forms like 7d, 12h, 30m, 45s")
    return timedelta(**{_UNIT[m.group(2)]: int(m.group(1))})


def parse_requirements(text: str) -> set[Requirement]:
    """Comma-separated subset of the Requirement values. Unknown token -> ConfigError."""
    out: set[Requirement] = set()
    for token in (t.strip() for t in text.split(",") if t.strip()):
        try:
            out.add(Requirement(token))
        except ValueError:
            allowed = ", ".join(r.value for r in Requirement)
            raise ConfigError(f"unknown --require {token!r}; allowed: {allowed}") from None
    if not out:
        allowed = ", ".join(r.value for r in Requirement)
        raise ConfigError("--require must name at least one of: " + allowed)
    return out


@dataclass(frozen=True)
class RequirementOutcome:
    requirement: Requirement
    passed: bool
    detail: str


@dataclass(frozen=True)
class VerifyReport:
    outcomes: tuple[RequirementOutcome, ...]

    @property
    def passed(self) -> bool:
        return all(o.passed for o in self.outcomes)


def _stamp_outcome(present: bool) -> RequirementOutcome:
    return RequirementOutcome(
        Requirement.stamp,
        present,
        "knock stamp present" if present else "no knock stamp on the manifest",
    )


def _sbom_outcome(present: bool) -> RequirementOutcome:
    return RequirementOutcome(
        Requirement.sbom,
        present,
        "SBOM referrer present" if present else "no SBOM referrer",
    )


def _signature_outcome(signed: bool) -> RequirementOutcome:
    return RequirementOutcome(
        Requirement.image_signature,
        signed,
        "verified image signature (admitted)" if signed else "no verifiable image signature",
    )


def _exception_outcome(exceptions: Sequence[PlacementException]) -> RequirementOutcome:
    if not exceptions:
        return RequirementOutcome(Requirement.exception, False, "no verifiable exception")
    newest = max(exceptions, key=lambda e: e.at)
    # One line whatever the person wrote: the text output is one line per requirement.
    by, why = (" ".join(text.split()) for text in (newest.by, newest.why))
    return RequirementOutcome(
        Requirement.exception,
        True,
        f"placed by exception, not admitted: {by} on {newest.at.isoformat()}: {why}",
    )


def _vsa_outcome(
    requirement: Requirement,
    verdicts: list[ReadVerdict],
    max_age: timedelta,
    now: datetime,
    repositories: Sequence[str],
) -> RequirementOutcome:
    """The last VSA signed of one kind; `verdicts` holds no other."""
    label = requirement.value
    # A re-judgment writes a new VSA and keeps the old one.
    newest = latest_verdict(verdicts)
    if newest is None:
        return RequirementOutcome(requirement, False, f"no verifiable {label} (VSA)")
    postdated = newest.postdated(now)
    if postdated is not None:
        # It wins over every later verdict and never gets too old. Refused, not skipped: the one
        # before it may be a PASSED that it was meant to replace.
        return RequirementOutcome(
            requirement,
            False,
            f"{label} {newest.verification_result} dated in the future: {postdated}",
        )
    if newest.repository not in repositories:
        named = newest.repository or "no repository"
        return RequirementOutcome(
            requirement, False, f"{label} names {named}, not {' or '.join(repositories)}"
        )
    age = max(now - newest.time_verified, timedelta(0))
    if newest.verification_result != PASSED:
        return RequirementOutcome(requirement, False, f"{label} {newest.verification_result}")
    if age > max_age:
        return RequirementOutcome(
            requirement,
            False,
            f"{label} reached {int(age.total_seconds())}s ago > "
            f"{int(max_age.total_seconds())}s allowed",
        )
    levels = f" ({', '.join(newest.verified_levels)})" if newest.verified_levels else ""
    return RequirementOutcome(
        requirement,
        True,
        f"{label} PASSED{levels}, reached {int(age.total_seconds())}s ago",
    )


def evaluate(
    *,
    requirements: set[Requirement],
    stamp_present: bool,
    sbom_present: bool,
    verdicts: list[ReadVerdict],
    max_age: timedelta,
    now: datetime,
    repositories: Sequence[str],
    image_signed: bool = False,
    exceptions: Sequence[PlacementException] = (),
) -> VerifyReport:
    outcomes: list[RequirementOutcome] = []
    if Requirement.stamp in requirements:
        outcomes.append(_stamp_outcome(stamp_present))
    if Requirement.verdict in requirements:
        judged = [v for v in verdicts if v.rests_on_regis]
        outcomes.append(_vsa_outcome(Requirement.verdict, judged, max_age, now, repositories))
    if Requirement.scan_threshold in requirements:
        scans = [v for v in verdicts if v.is_scan_threshold]
        outcomes.append(_vsa_outcome(Requirement.scan_threshold, scans, max_age, now, repositories))
    if Requirement.sbom in requirements:
        outcomes.append(_sbom_outcome(sbom_present))
    if Requirement.image_signature in requirements:
        outcomes.append(_signature_outcome(image_signed))
    if Requirement.exception in requirements:
        outcomes.append(_exception_outcome(exceptions))
    return VerifyReport(outcomes=tuple(outcomes))
