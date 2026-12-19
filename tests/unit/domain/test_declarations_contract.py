"""knock's declarations predicate against the schema regis publishes for it (regis ADR local/0023).

regis owns the predicate type and validates every predicate it reads against
tests/contracts/regis/declarations-v1.schema.json, a copy refreshed by `mise run contracts`.
A predicate knock writes that fails here would be ignored by regis, and the operator's
declarations lost.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from knock.domain.declarations import DECLARATIONS_PREDICATE_TYPE, build_declarations_statement

SCHEMA_PATH = Path(__file__).parents[2] / "contracts" / "regis" / "declarations-v1.schema.json"


@pytest.fixture(scope="module")
def validator() -> jsonschema.Draft202012Validator:
    schema = json.loads(SCHEMA_PATH.read_text())
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def _predicate(analyzers: dict[str, dict[str, str]]) -> dict[str, Any]:
    statement = build_declarations_statement(
        subject_name="reg.local/lib/node:22",
        subject_digest="sha256:abc",
        analyzers=analyzers,
        # what the system clock gives reconcile: aware, in UTC
        attested_at=datetime(2026, 12, 18, 10, 0, tzinfo=UTC).isoformat(),
    )
    assert statement["predicateType"] == DECLARATIONS_PREDICATE_TYPE
    return statement["predicate"]


@pytest.mark.parametrize(
    "analyzers",
    [
        {},  # a retraction
        {"endoflife": {"product": "nodejs"}},
        {"endoflife": {"product": "nodejs", "version": "22"}, "scorecarddev": {"repo": "x"}},
    ],
)
def test_what_knock_writes_is_a_valid_declarations_predicate(
    validator: jsonschema.Draft202012Validator, analyzers: dict[str, dict[str, str]]
) -> None:
    errors = [e.message for e in validator.iter_errors(_predicate(analyzers))]
    assert errors == []


def test_knock_writes_every_key_regis_requires(validator: jsonschema.Draft202012Validator) -> None:
    required = set(validator.schema.get("required", []))
    assert required <= set(_predicate({}))
