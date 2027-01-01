"""`knock sign-verdicts`: sign what an orchestrator decided again on images already placed.

Each verdict is a new SLSA VSA next to the ones the digest carries, and the last one signed
holds (ADR 0075). The report it rests on is attested first. Nothing else is written: no copy, no
tag, no stamp, no image signature. A re-judgment confirms or withdraws an admission and never
replaces one: `PASSED` is signed only on an image that carries the admission signature. Neither
result is signed against the conclusion of its report (ADR 0077).
"""

from __future__ import annotations

from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from knock.config import RegistryConfig, match_registry_by_host
from knock.domain.admission import JudgedReport, ReportRefusedError, inherited_sources
from knock.domain.admission_report import (
    REPORT_PREDICATE_TYPE,
    analyzed_digest,
    build_report_statement,
)
from knock.domain.attestation import (
    DEFAULT_BUILDER_ID,
    DEPENDENCY_PREDICATE_TYPE,
    PROVENANCE_PREDICATE_TYPE,
)
from knock.domain.rejudgment import (
    Rejudgment,
    Rejudgments,
    SignedVerdict,
    SignedVerdicts,
    VerdictRefusal,
    VerdictStatus,
)
from knock.domain.verdict import (
    PASSED,
    VSA_PREDICATE_TYPE,
    ReadVerdict,
    build_verdict_statement,
    canonical_digest,
    cites,
    latest_verdict,
    read_verdicts,
    report_verdict,
)
from knock.errors import ConfigError, ImageNotFoundError, exit_code_for
from knock.ports.attestor import AttestorPort
from knock.ports.clock import ClockPort
from knock.ports.registry import RegistryPort
from knock.use_cases.registry_session import ensure_registry_session


@dataclass(frozen=True)
class SignedRun:
    """The document to hand back, and the worst exit code among its entries."""

    document: SignedVerdicts
    exit_code: int


def sign_verdicts(
    rejudgments: Rejudgments,
    *,
    reports: Mapping[tuple[str, str], Any],
    registry: RegistryPort,
    attestor: AttestorPort | None,
    clock: ClockPort,
    roster: dict[str, RegistryConfig],
    builder_id: str = "",
    max_concurrency: int = 1,
) -> SignedRun:
    """Sign one verdict per entry. `reports` holds each entry's report, already read, by its
    key. One entry that fails never stops the others."""
    if attestor is None:
        raise ConfigError("knock sign-verdicts needs KNOCK_ATTEST_SIGNER configured")
    signer = attestor
    logged_in: set[str] = set()

    def one(entry: Rejudgment) -> tuple[SignedVerdict, int]:
        def outcome(
            status: VerdictStatus,
            message: str | None = None,
            reason: VerdictRefusal | None = None,
        ) -> SignedVerdict:
            return SignedVerdict(
                destination=entry.destination,
                digest=entry.digest,
                result=entry.result,
                status=status,
                reason=reason,
                message=message,
            )

        image = f"{entry.destination}@{entry.digest}"
        try:
            match = match_registry_by_host(image, roster)
            if match is not None:
                ensure_registry_session(registry, match[1], logged_in)
            registry.get_annotations(image)  # cosign does not tell an absent image from a bare one
            judged = _read_report(signer, image, entry, reports.get(entry.key), now=clock.now())
            judged.must_conclude(entry.result)
            if entry.result == PASSED and not signer.verify_signature(image):
                return outcome(
                    "refused",
                    "the image carries no admission signature: only an admission can accept it",
                    "not-admitted",
                ), 1
            # Sending an entry again is safe: an orchestrator may stop before it records this.
            current = last_verdict(signer, image)
            if (
                current is not None
                and current.verification_result == entry.result
                and cites(current, judged.content)
            ):
                return outcome("unchanged"), 0
            attested = _attest_report(signer, image, entry.digest, judged)
            signer.attest(
                image,
                build_verdict_statement(
                    subject_name=image,
                    subject_digest=entry.digest,
                    verdict=report_verdict(
                        report=judged.content,
                        result=entry.result,
                        repository=entry.destination,
                        digest=entry.digest,
                        verifier_id=builder_id or DEFAULT_BUILDER_ID,
                        now=clock.now(),
                        report_attestation=attested,
                    ),
                ),
            )
            return outcome("signed"), 0
        except ImageNotFoundError:
            return outcome("absent"), 0
        except ReportRefusedError as exc:
            return outcome("refused", str(exc), exc.reason), exit_code_for(exc)
        except Exception as exc:
            return outcome("failed", f"{type(exc).__name__}: {exc}"), exit_code_for(exc)

    with ThreadPoolExecutor(max_workers=max_concurrency) as executor:
        done = list(executor.map(one, rejudgments.entries))
    return SignedRun(
        document=SignedVerdicts(entries=[verdict for verdict, _code in done]),
        exit_code=max((code for _verdict, code in done), default=0),
    )


def last_verdict(attestor: AttestorPort, image: str) -> ReadVerdict | None:
    """The verdict in force on `image`, from any trusted signer. A scan threshold is not one."""
    signed = read_verdicts(attestor.trusted_predicates(image, VSA_PREDICATE_TYPE))
    return latest_verdict(v for v in signed if v.rests_on_regis)


def _attest_report(attestor: AttestorPort, image: str, digest: str, judged: JudgedReport) -> str:
    """Attest the report on the image, unless a trusted signer did: the admission on this same
    report, or an earlier run stopped before it signed the verdict. Returns the digest of the new
    attestation's manifest, "" when it is not known; a verdict cites the report's own digest."""
    wanted = canonical_digest(dict(judged.content))
    attached = attestor.trusted_predicates(image, REPORT_PREDICATE_TYPE)
    if any(canonical_digest(report) == wanted for report in attached):
        return ""
    return attestor.attest(
        image,
        build_report_statement(subject_name=image, subject_digest=digest, report=judged.content),
    ).referrer_digest


def _read_report(
    attestor: AttestorPort, image: str, entry: Rejudgment, report: Any, *, now: datetime
) -> JudgedReport:
    """Check that `report` is about the placed image, or about a source it inherits from.

    The link to the source is read in the image's signed lineage, never in its annotations:
    whoever can push an image can write those.
    """
    judged = analyzed_digest(report) if isinstance(report, Mapping) else None
    if judged is None or judged == entry.digest:
        return JudgedReport.read(report, entry.digest, now=now)
    sources = inherited_sources(
        copies=attestor.trusted_predicates(image, DEPENDENCY_PREDICATE_TYPE),
        rebuilds=attestor.trusted_predicates(image, PROVENANCE_PREDICATE_TYPE),
    )
    if judged not in sources:
        raise ReportRefusedError(
            "report-mismatch",
            f"the report judged {judged}, which is neither {entry.digest} nor a source whose "
            "verdict it inherits by a lineage signed by a trusted key",
        )
    return JudgedReport.read(report, judged, now=now)
