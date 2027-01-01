"""Use case: admit an image where it already is, without copying it (#435)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from knock.config import RegistryConfig
from knock.domain.admission import ReportRefusedError
from knock.domain.admission_report import REPORT_PREDICATE_TYPE
from knock.domain.attestation import DEPENDENCY_PREDICATE_TYPE, PROVENANCE_PREDICATE_TYPE
from knock.domain.placement_exception import SCAI_PREDICATE_TYPE
from knock.domain.verdict import (
    FAILED,
    PASSED,
    VSA_PREDICATE_TYPE,
    VerdictResult,
    build_verdict_statement,
    report_verdict,
)
from knock.domain.verify import DEFAULT_REQUIRE, parse_requirements
from knock.errors import AdmissionRefusedError, ConfigError, CosignError
from knock.use_cases.admit import admit_in_place
from knock.use_cases.verify import verify_image
from tests.fakes.attestor import FakeAttestor
from tests.fakes.clock import FakeClock
from tests.fakes.registry import FakeRegistryPort

NOW = datetime(2027, 1, 1, 12, tzinfo=UTC)
REPO = "reg.local/apps/web"
D = "sha256:" + "a" * 64
IMAGE = f"{REPO}@{D}"
STAMP = {"io.knock.policy": "web"}


def _report(digest: str = D, conclusion: str | None = "accepted", at: int = 30) -> dict[str, Any]:
    playbook = {"ruleset_hash": "sha256:" + "f" * 64, "tier": "Gold"}
    return {
        "request": {"digest": digest, "timestamp": f"2026-12-{at}T12:00:00+00:00"},
        "playbooks": [playbook | ({"conclusion": conclusion} if conclusion else {})],
    }


def _verdict(
    report: dict[str, Any], result: VerdictResult = PASSED, repository: str = REPO, days: int = 1
) -> dict[str, Any]:
    return build_verdict_statement(
        subject_name=IMAGE,
        subject_digest=D,
        verdict=report_verdict(
            report=report,
            result=result,
            repository=repository,
            digest=D,
            verifier_id="v",
            now=NOW - timedelta(days=days),
        ),
    )


def _admit(
    attestor: FakeAttestor | None, registry: FakeRegistryPort | None = None, **over: Any
) -> str:
    args: dict[str, Any] = {
        "image_ref": IMAGE,
        "report": _report(),
        "declared": ["reg.local/apps"],
        "label_prefix": "io.knock",
        "roster": {"only": RegistryConfig(host="reg.local")},
        **over,
    }
    return admit_in_place(
        args.pop("image_ref"),
        registry=registry or FakeRegistryPort(),
        attestor=attestor,
        now=NOW,
        **args,
    )


def test_signs_the_judged_digest_and_writes_nothing_else() -> None:
    attestor, registry = FakeAttestor(), FakeRegistryPort()
    assert _admit(attestor, registry) == "admitted"
    assert [(ref, s["predicateType"]) for ref, s in attestor.attested] == [
        (IMAGE, SCAI_PREDICATE_TYPE),
        (IMAGE, REPORT_PREDICATE_TYPE),
        (IMAGE, VSA_PREDICATE_TYPE),
    ]
    assert attestor.signed == [IMAGE]
    # No copy means no new digest and no tag written.
    assert registry.copied == [] and registry.annotated == []
    vsa = attestor.attested[-1][1]["predicate"]
    assert (vsa["verificationResult"], vsa["resourceUri"]) == (PASSED, f"oci://{IMAGE}")


def test_verify_accepts_it_by_default() -> None:
    attestor, registry = FakeAttestor(), FakeRegistryPort(digests={IMAGE: D})
    _admit(attestor, registry)
    done = verify_image(
        IMAGE,
        requirements=parse_requirements(DEFAULT_REQUIRE),
        registry=registry,
        attestor=attestor,
        clock=FakeClock(NOW),
        label_prefix="io.knock",
        max_age=timedelta(days=7),
    )
    assert done.passed


@pytest.mark.parametrize(
    ("report", "reason"),
    [
        (None, "report-missing"),
        (_report("sha256:" + "b" * 64), "report-mismatch"),
        (
            _report() | {"request": {"digest": D, "timestamp": "2126-01-01T00:00:00+00:00"}},
            "report-future-dated",
        ),
        (_report(conclusion="refused"), "conclusion-mismatch"),
        (_report(conclusion="inconclusive"), "conclusion-mismatch"),
        (_report(conclusion=None), "conclusion-mismatch"),
    ],
)
def test_a_report_that_does_not_accept_this_digest_signs_nothing(report: Any, reason: str) -> None:
    attestor = FakeAttestor()
    with pytest.raises(ReportRefusedError) as refused:
        _admit(attestor, report=report)
    assert refused.value.reason == reason
    assert attestor.attested == [] and attestor.signed == []


@pytest.mark.parametrize(
    "over",
    [
        {"declared": []},
        {"declared": ["reg.local/other"]},
        {"image_ref": f"{REPO}:1.0"},
        {"image_ref": f"{REPO}:1.0@{D}"},
    ],
)
def test_needs_a_declared_repository_and_a_digest(over: dict[str, Any]) -> None:
    attestor = FakeAttestor()
    with pytest.raises(ConfigError):
        _admit(attestor, **over)
    assert attestor.attested == [] and attestor.signed == []


def test_needs_a_signer() -> None:
    with pytest.raises(ConfigError, match="KNOCK_ATTEST_SIGNER"):
        _admit(None)


def test_a_stamp_without_a_signed_lineage_is_refused() -> None:
    attestor = FakeAttestor()
    with pytest.raises(AdmissionRefusedError, match="stamp"):
        _admit(attestor, FakeRegistryPort(annotations={IMAGE: STAMP}))
    assert attestor.attested == [] and attestor.signed == []


@pytest.mark.parametrize("kind", [DEPENDENCY_PREDICATE_TYPE, PROVENANCE_PREDICATE_TYPE])
def test_an_image_knock_placed_without_admitting_it_can_be_admitted(kind: str) -> None:
    attestor = FakeAttestor(statements={IMAGE: [{"predicateType": kind, "predicate": {"a": 1}}]})
    assert _admit(attestor, FakeRegistryPort(annotations={IMAGE: STAMP})) == "admitted"


def test_the_same_report_again_signs_nothing() -> None:
    attestor = FakeAttestor()
    _admit(attestor)
    before = len(attestor.attested)
    assert _admit(attestor) == "unchanged"
    assert len(attestor.attested) == before and attestor.signed == [IMAGE]


@pytest.mark.parametrize(
    "current",
    [
        _verdict(_report(at=31, conclusion="refused"), FAILED),
        # a refusal follows the digest into another repository
        _verdict(_report(at=31, conclusion="refused"), FAILED, "reg.local/apps/other"),
        _verdict(_report(at=29)),
    ],
)
def test_an_admitted_image_is_judged_again_not_admitted_again(current: dict[str, Any]) -> None:
    attestor = FakeAttestor(image_signed=True, others={IMAGE: [current]})
    with pytest.raises(AdmissionRefusedError, match="sign-verdicts"):
        _admit(attestor)
    assert attestor.attested == [] and attestor.signed == []


def test_a_copy_of_an_admitted_image_is_admitted_under_its_own_name() -> None:
    copied = _verdict(_report(), repository="reg.local/apps/other")
    attestor = FakeAttestor(image_signed=True, statements={IMAGE: [copied]})
    assert _admit(attestor) == "admitted"
    assert attestor.attested[-1][1]["predicate"]["resourceUri"] == f"oci://{IMAGE}"


def test_an_image_refused_before_any_admission_can_be_admitted() -> None:
    refused = _verdict(_report(at=29, conclusion="refused"), FAILED)
    assert _admit(FakeAttestor(others={IMAGE: [refused]})) == "admitted"


def test_a_signer_failure_is_an_error() -> None:
    with pytest.raises(CosignError):
        _admit(FakeAttestor(fail=True))
