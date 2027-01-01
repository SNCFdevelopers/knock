"""Domain: which regis reports can back an admission."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from knock.domain.admission import (
    AcceptedReport,
    JudgedReport,
    ReportRefusedError,
    inherited_sources,
)
from knock.domain.attestation import build_lineage_statement
from knock.domain.verdict import FAILED, PASSED

NOW = datetime(2027, 1, 1, 12, tzinfo=UTC)
D = "sha256:" + "a" * 64
PLAYBOOK = {
    "playbook_name": "standard",
    "ruleset_hash": "sha256:" + "f" * 64,
    "conclusion": "accepted",
}


def _report(**over: Any) -> dict[str, Any]:
    return {"request": {"digest": D}, "playbooks": [PLAYBOOK], **over}


def _concluding(conclusion: Any) -> dict[str, Any]:
    return _report(playbooks=[{**PLAYBOOK, "conclusion": conclusion}])


def test_a_report_that_accepted_the_digest_is_kept_as_is() -> None:
    report = _report()
    assert AcceptedReport.accept(report, D, now=NOW).content is report


@pytest.mark.parametrize(
    ("report", "reason", "message"),
    [
        (None, "report-missing", "no report"),
        ("not an object", "report-mismatch", "JSON object"),
        (_report(request={}), "report-mismatch", "which digest"),
        (_report(request={"digest": "sha256:other"}), "report-mismatch", "judged sha256:other"),
        (_report(playbooks=[]), "report-mismatch", "playbook"),
        (_report(playbooks=[PLAYBOOK, PLAYBOOK]), "report-mismatch", "2 playbooks"),
        (_concluding("refused"), "conclusion-mismatch", "concludes 'refused'"),
        (_concluding("inconclusive"), "conclusion-mismatch", "concludes 'inconclusive'"),
        (_concluding(None), "conclusion-mismatch", "no conclusion"),
        (_concluding(["accepted"]), "conclusion-mismatch", "concludes"),
    ],
    ids=[
        "missing",
        "not-an-object",
        "no-digest",
        "other-digest",
        "no-playbook",
        "two-playbooks",
        "refused",
        "inconclusive",
        "no-conclusion",
        "not-a-conclusion",
    ],
)
def test_a_report_that_cannot_back_an_admission_is_refused(
    report: Any, reason: str, message: str
) -> None:
    with pytest.raises(ReportRefusedError, match=message) as refused:
        AcceptedReport.accept(report, D, now=NOW)
    assert refused.value.reason == reason


@pytest.mark.parametrize(
    ("conclusion", "backs"),
    [("accepted", "PASSED"), ("refused", "FAILED"), ("inconclusive", None), (None, None)],
)
def test_a_report_backs_only_the_result_it_concludes(conclusion: Any, backs: str | None) -> None:
    judged = JudgedReport.read(_concluding(conclusion), D, now=NOW)
    for result in (PASSED, FAILED):
        if result == backs:
            judged.must_conclude(result)
        else:
            with pytest.raises(ReportRefusedError) as refused:
                judged.must_conclude(result)
            assert refused.value.reason == "conclusion-mismatch"


@pytest.mark.parametrize(
    ("ahead", "refused"),
    [(timedelta(minutes=5), False), (timedelta(minutes=5, seconds=1), True)],
    ids=["within-the-tolerance", "beyond-it"],
)
def test_a_report_dated_in_the_future_backs_no_verdict(ahead: timedelta, refused: bool) -> None:
    report = _report(request={"digest": D, "timestamp": (NOW + ahead).isoformat()})
    if not refused:
        assert JudgedReport.read(report, D, now=NOW).content is report
        return
    with pytest.raises(ReportRefusedError, match="in the future") as raised:
        JudgedReport.read(report, D, now=NOW)
    assert raised.value.reason == "report-future-dated"


SOURCE = "sha256:" + "b" * 64


def _lineage(steps: list[str], *, transformed: bool = True, remediated: bool = False) -> Any:
    return build_lineage_statement(
        subject_name="reg/app:1",
        subject_digest=D,
        policy="p",
        import_name="i",
        variant="default",
        source="docker.io/library/app",
        source_digest=SOURCE,
        source_tag="1",
        builder_id="",
        created="2027-01-01T00:00:00+00:00",
        transform_version="v",
        steps=[(s, {}) for s in steps],
        transformed=transformed,
        remediation=([("upgradePackages", {})], "1") if remediated else None,
    )["predicate"]


def test_a_copy_inherits_from_its_source() -> None:
    copy = _lineage([], transformed=False)
    assert inherited_sources(copies=[copy], rebuilds=[]) == {SOURCE}


@pytest.mark.parametrize(
    ("steps", "remediated", "inherits"),
    [
        (["injectCA", "setTimezone"], False, True),
        (["injectCA", "setUser"], False, False),
        (["stepOfALaterVersion"], False, False),
        (["injectCA"], True, False),
    ],
    ids=["adds-only", "alters-behavior", "unknown-step", "remediated"],
)
def test_only_a_rebuild_that_adds_inherits(
    steps: list[str], remediated: bool, inherits: bool
) -> None:
    rebuild = _lineage(steps, remediated=remediated)
    expected = {SOURCE} if inherits else set()
    assert inherited_sources(copies=[], rebuilds=[rebuild]) == expected


def test_a_provenance_knock_did_not_write_says_nothing() -> None:
    other = _lineage(["injectCA"])
    other["buildDefinition"]["buildType"] = "https://mobyproject.org/buildkit@v1"
    assert inherited_sources(copies=[{}], rebuilds=[other, {"x": 1}]) == frozenset()
