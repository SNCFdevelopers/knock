from __future__ import annotations

import pytest

from knock.domain.admission_report import (
    REPORT_PREDICATE_TYPE,
    analyzed_digest,
    build_report_statement,
    report_mismatch,
)

D = "sha256:" + "a" * 64


@pytest.mark.parametrize(
    ("request_", "expected"),
    [
        ({"digest": D}, D),
        ({"digest": "sha256-" + "a" * 64}, D),  # the tag-like spelling regis may write
        ({"digest": None, "tag": D}, D),  # analyzed as repo@digest
        ({"digest": None, "tag": "7.2"}, None),
        ({"digest": "sha256:"}, None),
        ("not an object", None),
    ],
)
def test_analyzed_digest(request_: object, expected: str | None) -> None:
    assert analyzed_digest({"request": request_}) == expected


def test_a_report_that_judged_the_digest_can_be_attested() -> None:
    assert report_mismatch({"request": {"digest": D}}, D) is None


@pytest.mark.parametrize(
    ("report", "why"),
    [
        ([], "not a JSON object"),
        ({"request": {"tag": "latest"}}, "does not say which digest"),
        ({"request": {"digest": "sha256:other"}}, "judged sha256:other, not"),
    ],
)
def test_a_report_is_refused_unless_it_judged_the_digest(report: object, why: str) -> None:
    assert why in (report_mismatch(report, D) or "")


def test_the_statement_wraps_the_report_as_is_on_the_placed_digest() -> None:
    report = {"schemaVersion": 7, "request": {"digest": D}, "results": {}}
    s = build_report_statement(subject_name="reg/x:1", subject_digest="sha256:out", report=report)
    assert s["predicateType"] == REPORT_PREDICATE_TYPE == "https://regis.dev/predicate/report/v1"
    assert s["subject"] == [{"name": "reg/x:1", "digest": {"sha256": "out"}}]
    assert s["predicate"] == report
