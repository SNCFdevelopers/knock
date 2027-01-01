"""The exception a person takes to place an image despite its verdict, and its attestation."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from knock.domain.gate import PlannedOperation, ReconcilePlan
from knock.domain.placement_exception import (
    EXCEPTION_ATTRIBUTE,
    SCAI_PREDICATE_TYPE,
    PlacementException,
    build_exception_statement,
    read_exceptions,
)

TAKEN = {"by": "jane.doe", "why": "fix due next week", "at": "2026-10-10T16:13:29Z"}
OPERATION = {
    "policy": "redis",
    "kind": "import",
    "destination": "reg.local/hub/redis",
    "tag": "7.2.5",
    "source": "docker.io/library/redis",
    "sourceTag": "7.2.5",
    "sourceDigest": "sha256:s",
}


@pytest.mark.parametrize("field", ["by", "why", "at"])
@pytest.mark.parametrize("value", [None, "", "  "])
def test_an_exception_needs_a_person_a_rationale_and_a_date(field: str, value: str | None) -> None:
    taken = {k: v for k, v in TAKEN.items() if k != field}
    if value is not None:
        taken[field] = value
    with pytest.raises(ValidationError, match=field):
        PlacementException.model_validate(taken)


def test_a_date_without_a_time_zone_is_refused() -> None:
    with pytest.raises(ValidationError, match="timezone"):
        PlacementException.model_validate(TAKEN | {"at": "2026-10-10T16:13:29"})


@pytest.mark.parametrize(
    "other", [{"evidence": {"report": "r.json"}}, {"remediate": {"epoch": "2026-10-10"}}]
)
def test_an_operation_is_judged_or_repaired_or_excepted(other: dict[str, object]) -> None:
    with pytest.raises(ValidationError, match="exception"):
        PlannedOperation.model_validate(OPERATION | {"exception": TAKEN} | other)


def test_the_exception_is_outside_the_key() -> None:
    marked = PlannedOperation.model_validate(OPERATION | {"exception": TAKEN})
    assert marked.key() == PlannedOperation.model_validate(OPERATION).key()


def test_the_statement_is_a_scai_attribute_that_says_who_why_and_when() -> None:
    statement = build_exception_statement(
        subject_name="reg.local/hub/redis:7.2.5",
        subject_digest="sha256:abc",
        exception=PlacementException.model_validate(TAKEN),
    )
    assert statement == {
        "_type": "https://in-toto.io/Statement/v1",
        "subject": [{"name": "reg.local/hub/redis:7.2.5", "digest": {"sha256": "abc"}}],
        "predicateType": "https://in-toto.io/attestation/scai/v0.3",
        "predicate": {"attributes": [{"attribute": "PLACED_BY_EXCEPTION", "conditions": TAKEN}]},
    }
    assert statement["predicateType"] == SCAI_PREDICATE_TYPE


def test_the_shipped_plan_example_is_a_valid_exception() -> None:
    plan = ReconcilePlan.model_validate_json(
        Path("docs/examples/gate/plan-exception.json").read_text()
    )
    [op] = plan.operations
    assert op.exception is not None and op.evidence is None


def test_reading_back_keeps_only_complete_exceptions() -> None:
    def report(*attributes: object) -> dict[str, object]:
        return {"attributes": list(attributes), "producer": {"name": "ignored"}}

    read = read_exceptions(
        [
            report({"attribute": "WITH_STACK_PROTECTION"}),  # another producer's SCAI report
            report({"attribute": EXCEPTION_ATTRIBUTE}),  # says nothing of who or why
            report({"attribute": EXCEPTION_ATTRIBUTE, "conditions": TAKEN | {"by": ""}}),
            {"attributes": "garbage"},
            "garbage",
            report(
                {"attribute": "OTHER", "conditions": {"flags": "-O2"}},
                {"attribute": EXCEPTION_ATTRIBUTE, "conditions": TAKEN | {"ticket": "X-1"}},
            ),
        ]
    )
    assert [(e.by, e.why, e.at) for e in read] == [
        ("jane.doe", "fix due next week", datetime(2026, 10, 10, 16, 13, 29, tzinfo=UTC))
    ]
