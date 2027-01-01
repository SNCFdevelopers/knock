"""Domain: which regis reports can back an admission."""

from __future__ import annotations

from typing import Any

import pytest

from knock.domain.admission import JudgedReport, ReportRefusedError

D = "sha256:" + "a" * 64
PLAYBOOK = {"playbook_name": "standard", "ruleset_hash": "sha256:" + "f" * 64}


def _report(**over: Any) -> dict[str, Any]:
    return {"request": {"digest": D}, "playbooks": [PLAYBOOK], **over}


def test_a_report_that_judged_the_digest_is_accepted_as_is() -> None:
    report = _report()
    assert JudgedReport.accept(report, D).content is report


@pytest.mark.parametrize(
    ("report", "reason", "message"),
    [
        (None, "report-missing", "no report"),
        ("not an object", "report-mismatch", "JSON object"),
        (_report(request={}), "report-mismatch", "which digest"),
        (_report(request={"digest": "sha256:other"}), "report-mismatch", "judged sha256:other"),
        (_report(playbooks=[]), "report-mismatch", "playbook"),
        (_report(playbooks=[PLAYBOOK, PLAYBOOK]), "report-mismatch", "2 playbooks"),
    ],
    ids=["missing", "not-an-object", "no-digest", "other-digest", "no-playbook", "two-playbooks"],
)
def test_a_report_that_cannot_back_an_admission_is_refused(
    report: Any, reason: str, message: str
) -> None:
    with pytest.raises(ReportRefusedError, match=message) as refused:
        JudgedReport.accept(report, D)
    assert refused.value.reason == reason
