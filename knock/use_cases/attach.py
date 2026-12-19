"""Ingest an upstream scan report and attach it as a stamped OCI referrer.

knock does not run a scanner: the report is produced upstream (CI / registry-native
scanner / scan service) and handed in. This use case resolves the subject digest,
normalizes the report to a summary, and attaches the raw report as a referrer. With a
severity threshold and a signer, it also signs the verdict on that threshold as a SLSA
VSA (#389): the threshold is the policy, the attached report the input.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from knock.config import RegistryConfig, match_registry_by_host, resolve_registry
from knock.domain.attestation import DEFAULT_BUILDER_ID
from knock.domain.scan.constants import SCAN_RESULT_ARTIFACT_TYPE
from knock.domain.scan.detect import resolve_format
from knock.domain.scan.formats.registry import DEFAULT_REGISTRY, Registry
from knock.domain.scan.refs import pin_to_digest
from knock.domain.scan.summary import Severity, build_scan_annotations, gate_breached
from knock.domain.verdict import build_verdict_statement, scan_verdict
from knock.ports.attestor import AttestationRef, AttestorPort
from knock.ports.clock import ClockPort
from knock.ports.registry import RegistryPort
from knock.use_cases.registry_session import ensure_registry_session


@dataclass(frozen=True)
class ScanOutcome:
    subject_digest: str
    referrer_digest: str
    tool: str
    tool_version: str
    format: str
    facts: dict[str, str]
    timestamp: datetime
    attestation: AttestationRef | None = None


def attach_exit_code(outcome: ScanOutcome, *, fail_on: Severity | None) -> int:
    """1 when a severity gate is set and the scan breaches it, else 0."""
    if fail_on is not None and gate_breached(outcome.facts, fail_on):
        return 1
    return 0


def attach_scan(
    image_ref: str,
    report_bytes: bytes,
    *,
    registry: RegistryPort,
    clock: ClockPort,
    label_prefix: str,
    roster: dict[str, RegistryConfig] | None = None,
    registry_override: str | None = None,
    format_override: str | None = None,
    formats: Registry = DEFAULT_REGISTRY,
    attestor: AttestorPort | None = None,
    builder_id: str = "",
    fail_on: Severity | None = None,
) -> ScanOutcome:
    roster = roster or {}
    if registry_override is not None:
        _name, cfg = resolve_registry(registry_override, roster)
        ensure_registry_session(registry, cfg, set())
    else:
        match = match_registry_by_host(image_ref, roster)
        if match is not None:
            ensure_registry_session(registry, match[1], set())
    info = registry.inspect(image_ref)
    subject = pin_to_digest(image_ref, info.digest)
    fmt = resolve_format(report_bytes, format_override, formats)
    mapper = formats.get(fmt)
    summary = mapper.summarize(report_bytes)
    now = clock.now()
    annotations = build_scan_annotations(
        summary, prefix=label_prefix, subject_digest=info.digest, fmt=fmt, timestamp=now
    )
    referrer = registry.put_referrer(
        subject,
        SCAN_RESULT_ARTIFACT_TYPE,
        annotations,
        blob=report_bytes,
        media_type=mapper.report_media_type,
    )
    attestation: AttestationRef | None = None
    # A verdict needs a policy: without a threshold, nothing was judged, nothing is signed.
    if attestor is not None and fail_on is not None:
        verdict = scan_verdict(
            repository=subject.split("@", 1)[0],
            digest=info.digest,
            verifier_id=builder_id or DEFAULT_BUILDER_ID,
            scanner_name=summary.tool,
            scanner_version=summary.tool_version,
            fail_on=fail_on.value,
            passed=not gate_breached(summary.facts, fail_on),
            scan_referrer=referrer,
            now=now,
        )
        attestation = attestor.attest(
            subject,
            build_verdict_statement(
                subject_name=image_ref, subject_digest=info.digest, verdict=verdict
            ),
        )
    return ScanOutcome(
        subject_digest=info.digest,
        referrer_digest=referrer,
        tool=summary.tool,
        tool_version=summary.tool_version,
        format=fmt,
        facts=summary.facts,
        timestamp=now,
        attestation=attestation,
    )
