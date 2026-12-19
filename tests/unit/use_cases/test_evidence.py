from __future__ import annotations

import json
from pathlib import Path

import pytest

from knock.domain.gate import Evidence, PlannedOperation, ReconcilePlan
from knock.errors import ConfigError
from knock.use_cases.evidence import plan_reports, read_report


def _op(tag: str, report: str | None) -> PlannedOperation:
    return PlannedOperation(
        policy="p",
        kind="import",
        destination="reg/x",
        tag=tag,
        source="docker.io/library/x",
        source_tag=tag,
        source_digest="sha256:s",
        evidence=Evidence(report=report) if report else None,
    )


def test_reports_are_read_relative_to_the_plan(tmp_path: Path) -> None:
    (tmp_path / "r.json").write_text(json.dumps({"request": {"digest": "sha256:s"}}))
    plan = ReconcilePlan(operations=[_op("1", "r.json"), _op("2", None)])
    reports = plan_reports(plan, base=tmp_path)
    assert reports == {plan.operations[0].key(): {"request": {"digest": "sha256:s"}}}


def test_an_absolute_path_is_read_as_is(tmp_path: Path) -> None:
    target = tmp_path / "abs.json"
    target.write_text("{}")
    assert read_report(str(target), base=Path("/nowhere")) == {}


@pytest.mark.parametrize("content", [None, "not json"])
def test_an_unreadable_report_is_a_config_error(tmp_path: Path, content: str | None) -> None:
    if content is not None:
        (tmp_path / "r.json").write_text(content)
    with pytest.raises(ConfigError, match=r"evidence report r\.json"):
        read_report("r.json", base=tmp_path)
