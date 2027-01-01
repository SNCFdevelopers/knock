"""Use case: sign what an orchestrator decided again on images already placed."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from knock.config import RegistryConfig
from knock.domain.admission_report import REPORT_PREDICATE_TYPE
from knock.domain.attestation import DEFAULT_BUILDER_ID, build_lineage_statement
from knock.domain.placement_exception import PlacementException
from knock.domain.rejudgment import Rejudgments
from knock.domain.verdict import VSA_PREDICATE_TYPE, canonical_digest
from knock.domain.verify import Requirement
from knock.errors import ConfigError, CosignError
from knock.ports.attestor import AttestationRef
from knock.use_cases.publisher import LandedImage, Publisher
from knock.use_cases.sign_verdicts import SignedRun, sign_verdicts
from knock.use_cases.verify import verify_image
from tests.fakes.attestor import FakeAttestor
from tests.fakes.clock import FakeClock
from tests.fakes.registry import FakeRegistryPort

NOW = datetime(2027, 1, 1, 12, tzinfo=UTC)
REPO = "reg.local/demo/redis"
D = "sha256:" + "a" * 64
SOURCE = "sha256:" + "b" * 64
IMAGE = f"{REPO}@{D}"
ANALYZED = "2026-12-30T12:00:00+00:00"
CONCLUDES = {"PASSED": "accepted", "FAILED": "refused"}


def _report(
    digest: str = D, ruleset: str = "f", conclusion: str | None = "refused"
) -> dict[str, Any]:
    playbook = {"ruleset_hash": "sha256:" + ruleset * 64, "tier": "Gold"}
    return {
        "request": {"digest": digest, "timestamp": ANALYZED},
        "playbooks": [playbook | ({"conclusion": conclusion} if conclusion else {})],
    }


def _entry(result: str = "FAILED", digest: str = D) -> dict[str, Any]:
    return {
        "destination": REPO,
        "digest": digest,
        "result": result,
        "evidence": {"report": "r.json"},
    }


def _run(
    *entries: dict[str, Any],
    report: Any = None,
    attestor: FakeAttestor | None = None,
    registry: FakeRegistryPort | None = None,
    now: datetime = NOW,
    **over: Any,
) -> SignedRun:
    doc = Rejudgments.model_validate({"entries": list(entries)})
    return sign_verdicts(
        doc,
        reports={
            e.key: report or _report(e.digest, conclusion=CONCLUDES[e.result]) for e in doc.entries
        },
        registry=registry or FakeRegistryPort(),
        attestor=attestor or FakeAttestor(),
        clock=FakeClock(now),
        roster={"only": RegistryConfig(host="reg.local")},
        **over,
    )


def _statuses(run: SignedRun) -> list[str]:
    return [e.status for e in run.document.entries]


def _copy_of_source() -> dict[str, Any]:
    return build_lineage_statement(
        subject_name=f"{REPO}:1",
        subject_digest=D,
        policy="p",
        import_name="i",
        variant="default",
        source="docker.io/library/redis",
        source_digest=SOURCE,
        source_tag="1",
        builder_id="",
        created=ANALYZED,
        transform_version="",
        steps=[],
        transformed=False,
    )


@pytest.mark.parametrize("result", ["PASSED", "FAILED"])
def test_signs_the_report_and_the_verdict_and_nothing_else(
    result: str,
) -> None:
    attestor, registry = FakeAttestor(image_signed=True), FakeRegistryPort()
    run = _run(_entry(result), attestor=attestor, registry=registry)
    assert (_statuses(run), run.exit_code) == (["signed"], 0)
    assert [subject for subject, _ in attestor.attested] == [IMAGE, IMAGE]
    report, statement = (s for _, s in attestor.attested)
    judged = _report(conclusion=CONCLUDES[result])
    assert report["predicateType"] == REPORT_PREDICATE_TYPE and report["predicate"] == judged
    assert statement["predicateType"] == VSA_PREDICATE_TYPE
    predicate = statement["predicate"]
    assert predicate["verificationResult"] == result
    assert predicate["timeVerified"] == ANALYZED
    assert predicate["timestamp"] == NOW.isoformat()
    assert predicate["verifier"]["id"] == DEFAULT_BUILDER_ID
    assert predicate["inputAttestations"] == [
        {
            "name": REPORT_PREDICATE_TYPE,
            "digest": {"sha256": canonical_digest(judged)},
            "uri": f"oci://{REPO}@sha256:fakeattestation",
        }
    ]
    assert attestor.signed == [] and registry.copied == [] and registry.annotated == []


def test_a_report_on_the_source_backs_the_image_that_inherits_from_it() -> None:
    # the admission key signed the lineage, another key signs the verdict
    attestor = FakeAttestor(others={IMAGE: [_copy_of_source()]})
    run = _run(_entry(), report=_report(SOURCE), attestor=attestor)
    assert _statuses(run) == ["signed"]


@pytest.mark.parametrize(
    "report",
    [_report(SOURCE), {"request": {}}, ["no report"], {"request": {"digest": D}}],
    ids=["another-image", "no-digest", "not-an-object", "no-playbook"],
)
def test_a_report_that_cannot_back_the_image_signs_nothing(report: Any) -> None:
    attestor = FakeAttestor()
    run = _run(_entry(), report=report, attestor=attestor)
    assert (_statuses(run), run.exit_code) == (["refused"], 1)
    assert run.document.entries[0].message
    assert run.document.entries[0].reason == "report-mismatch"
    assert attestor.attested == []


@pytest.mark.parametrize(
    ("result", "conclusion"),
    [("PASSED", c) for c in ("refused", "inconclusive", None)]
    + [("FAILED", c) for c in ("accepted", "inconclusive", None)],
)
@pytest.mark.parametrize("judged", [D, SOURCE], ids=["own-report", "report-of-the-source"])
def test_a_result_its_report_does_not_conclude_is_not_signed(
    result: str, conclusion: str | None, judged: str
) -> None:
    attestor = FakeAttestor(image_signed=True, others={IMAGE: [_copy_of_source()]})
    run = _run(_entry(result), report=_report(judged, conclusion=conclusion), attestor=attestor)
    assert (_statuses(run), run.exit_code) == (["refused"], 1)
    assert run.document.entries[0].reason == "conclusion-mismatch"
    assert attestor.attested == []


@pytest.mark.parametrize("result", ["PASSED", "FAILED"])
@pytest.mark.parametrize("judged", [D, SOURCE], ids=["own-report", "report-of-the-source"])
def test_a_report_dated_in_the_future_signs_nothing(result: str, judged: str) -> None:
    attestor = FakeAttestor(image_signed=True, others={IMAGE: [_copy_of_source()]})
    report = _report(judged, conclusion=CONCLUDES[result])
    report["request"]["timestamp"] = (NOW + timedelta(hours=1)).isoformat()
    run = _run(_entry(result), report=report, attestor=attestor)
    assert (_statuses(run), run.exit_code) == (["refused"], 1)
    assert run.document.entries[0].reason == "report-future-dated"
    assert attestor.attested == []


def test_a_pass_is_refused_on_an_image_that_was_not_admitted() -> None:
    attestor = FakeAttestor()
    run = _run(_entry("PASSED"), attestor=attestor)
    assert (_statuses(run), run.exit_code) == (["refused"], 1)
    assert run.document.entries[0].reason == "not-admitted"
    assert attestor.attested == []
    # a PASSED signed by other means does not make it accepted either
    _run(_entry("PASSED"), attestor=(forged := FakeAttestor(image_signed=True)))
    never_admitted = FakeAttestor(others={IMAGE: [s for _, s in forged.attested]})
    assert _statuses(_run(_entry("PASSED"), attestor=never_admitted)) == ["refused"]


def test_a_refusal_is_signed_on_an_image_placed_by_exception() -> None:
    attestor, registry = FakeAttestor(), FakeRegistryPort(digests={IMAGE: D})
    Publisher(registry=registry, attestor=attestor, verifier_id="", now=NOW).place_by_exception(
        LandedImage(repository=REPO, tag="1", digest=D),
        PlacementException(by="user:default/alice", why="needed", at=NOW),
    )
    assert _statuses(_run(_entry("FAILED"), attestor=attestor)) == ["signed"]
    assert _statuses(_run(_entry("PASSED"), attestor=attestor)) == ["refused"]


def test_an_interrupted_entry_attests_its_report_once() -> None:
    class Interrupted(FakeAttestor):
        down = True

        def attest(self, subject_ref: str, statement: dict[str, Any]) -> AttestationRef:
            if self.down and statement["predicateType"] == VSA_PREDICATE_TYPE:
                raise CosignError("killed before the verdict")
            return super().attest(subject_ref, statement)

    attestor = Interrupted()
    assert _statuses(_run(_entry(), attestor=attestor)) == ["failed"]
    attestor.down = False
    assert _statuses(_run(_entry(), attestor=attestor)) == ["signed"]
    assert _statuses(_run(_entry(), attestor=attestor)) == ["unchanged"]
    kinds = [s["predicateType"] for _, s in attestor.attested]
    assert kinds == [REPORT_PREDICATE_TYPE, VSA_PREDICATE_TYPE]
    (cited,) = attestor.attested[1][1]["predicate"]["inputAttestations"]
    assert cited["digest"] == {"sha256": canonical_digest(attestor.attested[0][1]["predicate"])}


def test_sending_an_entry_again_signs_nothing_more() -> None:
    attestor = FakeAttestor(image_signed=True)
    assert _statuses(_run(_entry("PASSED"), attestor=attestor)) == ["signed"]
    later = NOW + timedelta(hours=1)
    assert _statuses(_run(_entry("PASSED"), attestor=attestor, now=later)) == ["unchanged"]
    assert len(attestor.attested) == 2
    # a decision that changed, on the same report or under another playbook, is signed
    assert _statuses(_run(_entry("FAILED"), attestor=attestor, now=later)) == ["signed"]
    replayed = _report(ruleset="e")
    assert _statuses(_run(_entry("FAILED"), report=replayed, attestor=attestor, now=later)) == [
        "signed"
    ]


def test_an_absent_image_and_an_outage_do_not_stop_the_others() -> None:
    gone, broken = ("sha256:" + c * 64 for c in "cd")
    registry = FakeRegistryPort(absent={f"{REPO}@{gone}"}, fail_get={f"{REPO}@{broken}"})
    run = _run(
        _entry(digest=gone),
        _entry(digest=broken),
        _entry(),
        registry=registry,
        max_concurrency=2,
    )
    assert _statuses(run) == ["absent", "failed", "signed"]
    assert run.exit_code == 2
    assert "RegctlError" in (run.document.entries[1].message or "")
    only_gone = _run(_entry(digest=gone), registry=registry)
    assert only_gone.exit_code == 0


def test_needs_a_signer() -> None:
    with pytest.raises(ConfigError, match="KNOCK_ATTEST_SIGNER"):
        sign_verdicts(
            Rejudgments(),
            reports={},
            registry=FakeRegistryPort(),
            attestor=None,
            clock=FakeClock(NOW),
            roster={},
        )


@pytest.mark.parametrize(
    "entries",
    [
        [_entry("PASSED"), _entry("FAILED")],
        [_entry("UNKNOWN")],
        [_entry() | {"digest": "7.2.5"}],
        [_entry() | {"destination": f"{REPO}:7.2.5"}],
    ],
    ids=["judged-twice", "result", "tag-for-digest", "tagged-destination"],
)
def test_a_document_that_is_not_clear_is_refused(entries: list[dict[str, Any]]) -> None:
    with pytest.raises(ValueError, match="Rejudgments"):
        Rejudgments.model_validate({"entries": entries})


def test_verify_refuses_an_admitted_image_once_its_report_is_judged_failed() -> None:
    from knock.domain.admission import AcceptedReport

    attestor, registry = FakeAttestor(), FakeRegistryPort(digests={IMAGE: D})
    publisher = Publisher(registry=registry, attestor=attestor, verifier_id="", now=NOW)
    landed = LandedImage(repository=REPO, tag="1", digest=D)
    publisher.admit(landed, AcceptedReport.accept(_report(conclusion="accepted"), D, now=NOW))

    def passes() -> bool:
        return verify_image(
            IMAGE,
            requirements={Requirement.verdict},
            registry=registry,
            attestor=attestor,
            clock=FakeClock(NOW + timedelta(hours=2)),
            label_prefix="io.knock",
            max_age=timedelta(days=7),
        ).passed

    assert passes()
    _run(_entry("FAILED"), attestor=attestor, now=NOW + timedelta(hours=1))
    assert not passes()
    _run(_entry("PASSED"), attestor=attestor, now=NOW + timedelta(hours=2))
    assert passes()
