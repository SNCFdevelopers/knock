"""`knock admit`: admit an image where it already is (#435, ADR 0079).

The image was built in-house, or reached the registry without knock. Nothing is copied, tagged or
stamped: knock signs the report, the verdict and the image on the digest that was judged, and
says that it did not place it. Only the repositories the platform declared can be admitted this
way: every other image enters through a policy.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any, Literal

from knock.config import RegistryConfig, match_registry_by_host
from knock.domain.admission import AcceptedReport
from knock.domain.attestation import DEPENDENCY_PREDICATE_TYPE, PROVENANCE_PREDICATE_TYPE
from knock.domain.coverage import is_stamped
from knock.domain.in_place import is_declared, split_digest_ref
from knock.domain.verdict import FAILED, cites, resource_uri
from knock.errors import AdmissionRefusedError, ConfigError
from knock.ports.attestor import AttestorPort
from knock.ports.registry import RegistryPort
from knock.use_cases.publisher import Publisher
from knock.use_cases.registry_session import ensure_registry_session
from knock.use_cases.sign_verdicts import last_verdict

AdmitStatus = Literal["admitted", "unchanged"]


def admit_in_place(
    image_ref: str,
    *,
    report: Any,
    declared: Sequence[str],
    registry: RegistryPort,
    attestor: AttestorPort | None,
    now: datetime,
    roster: dict[str, RegistryConfig],
    label_prefix: str,
    builder_id: str = "",
) -> AdmitStatus:
    """Admit `image_ref`, pinned by digest, on `report`. `declared` lists the prefixes of the
    repositories open to it. Everything is checked before anything is signed."""
    if attestor is None:
        raise ConfigError("knock admit needs KNOCK_ATTEST_SIGNER configured")
    parts = split_digest_ref(image_ref)
    if parts is None:
        raise ConfigError(
            f"{image_ref!r} is not an image by digest: give <registry>/<repository>@sha256:…, "
            "without a tag"
        )
    repository, digest = parts
    if not is_declared(repository, declared):
        raise ConfigError(
            f"{repository} is not open to an admission in place: declare it in "
            "KNOCK_ADMIT_IN_PLACE, or bring the image in through a policy"
        )
    judged = AcceptedReport.accept(report, digest, now=now)

    match = match_registry_by_host(image_ref, roster)
    if match is not None:
        ensure_registry_session(registry, match[1], set())
    _digest, annotations = registry.get_annotations(image_ref)
    # The stamp is not signed. Signing an image that claims to come from knock, and does not,
    # would vouch for a provenance knock never gave.
    if (
        label_prefix
        and is_stamped(annotations, prefix=label_prefix)
        and not any(
            attestor.trusted_predicates(image_ref, kind)
            for kind in (DEPENDENCY_PREDICATE_TYPE, PROVENANCE_PREDICATE_TYPE)
        )
    ):
        raise AdmissionRefusedError(
            f"{image_ref} carries knock's stamp and no lineage signed by a trusted key: "
            "nothing proves that knock placed it"
        )

    if attestor.verify_signature(image_ref):
        current = last_verdict(attestor, image_ref)
        # A verdict that names another repository came with a copy, and holds only there. A refusal
        # is about the digest, wherever it was given.
        here = current is not None and current.resource_uri == resource_uri(repository, digest)
        if current is not None and (here or current.verification_result == FAILED):
            if current.verification_result != FAILED and cites(current, judged.content):
                return "unchanged"
            raise AdmissionRefusedError(
                f"{image_ref} is already admitted, and its last verdict is "
                f"{current.verification_result} on another report: sign a new verdict with "
                "knock sign-verdicts"
            )
    Publisher(registry=registry, attestor=attestor, verifier_id=builder_id, now=now).admit_in_place(
        repository, digest, judged
    )
    return "admitted"
