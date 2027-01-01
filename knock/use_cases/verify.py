"""Resolve a digest's facts (stamp annotations, SBOM referrers, verified verdicts,
the verified image signature and exceptions) and evaluate them into a single pass/fail report.
Read-only: no copy / annotate / put / delete.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta

from knock.config import RegistryConfig, match_registry_by_host, resolve_registry
from knock.domain.placement_exception import (
    SCAI_PREDICATE_TYPE,
    PlacementException,
    read_exceptions,
)
from knock.domain.scan.refs import pin_to_digest, repository_of
from knock.domain.verdict import VSA_PREDICATE_TYPE, ReadVerdict, read_verdicts
from knock.domain.verify import (
    IdentityRemap,
    Requirement,
    VerifyReport,
    accepted_repositories,
    evaluate,
)
from knock.errors import ConfigError
from knock.ports.attestor import AttestorPort
from knock.ports.clock import ClockPort
from knock.ports.registry import RegistryPort
from knock.use_cases.registry_session import ensure_registry_session

_SBOM_TYPES = ("application/spdx+json", "application/vnd.cyclonedx+json")

# What only a signature proves: reading it needs a signer to trust.
_SIGNED = frozenset(
    {
        Requirement.verdict,
        Requirement.scan_threshold,
        Requirement.image_signature,
        Requirement.exception,
    }
)


def verify_exit_code(report: VerifyReport) -> int:
    return 0 if report.passed else 1


def verify_image(
    image_ref: str,
    *,
    requirements: set[Requirement],
    registry: RegistryPort,
    attestor: AttestorPort | None,
    clock: ClockPort,
    label_prefix: str,
    max_age: timedelta,
    roster: dict[str, RegistryConfig] | None = None,
    registry_override: str | None = None,
    remap_identity: Sequence[IdentityRemap] = (),
) -> VerifyReport:
    roster = roster or {}
    if registry_override is not None:
        _name, cfg = resolve_registry(registry_override, roster)
        ensure_registry_session(registry, cfg, set())
    else:
        match = match_registry_by_host(image_ref, roster)
        if match is not None:
            ensure_registry_session(registry, match[1], set())

    digest, annotations = registry.get_annotations(image_ref)
    subject = pin_to_digest(image_ref, digest)

    stamp_present = bool(label_prefix) and f"{label_prefix}.artifact.type" in annotations

    sbom_present = False
    if Requirement.sbom in requirements:
        sbom_present = any(registry.list_referrers(subject, at) for at in _SBOM_TYPES)

    verdicts: list[ReadVerdict] = []
    image_signed = False
    exceptions: list[PlacementException] = []
    signed = requirements & _SIGNED
    if signed:
        if attestor is None:
            raise ConfigError(
                f"knock verify --require {','.join(sorted(signed))} needs "
                "KNOCK_ATTEST_SIGNER configured"
            )
        if signed & {Requirement.verdict, Requirement.scan_threshold}:
            verdicts = read_verdicts(attestor.trusted_predicates(subject, VSA_PREDICATE_TYPE))
        if Requirement.image_signature in signed:
            image_signed = attestor.verify_signature(subject)
        if Requirement.exception in signed:
            exceptions = read_exceptions(attestor.predicates(subject, SCAI_PREDICATE_TYPE))

    return evaluate(
        requirements=requirements,
        stamp_present=stamp_present,
        sbom_present=sbom_present,
        verdicts=verdicts,
        max_age=max_age,
        now=clock.now(),
        repositories=accepted_repositories(repository_of(image_ref), remap_identity),
        image_signed=image_signed,
        exceptions=exceptions,
    )
