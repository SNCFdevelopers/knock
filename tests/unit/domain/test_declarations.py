"""The declarations attestation regis reads (regis ADR local/0023): built, and read back."""

from __future__ import annotations

from typing import Any

import pytest

from knock.domain.declarations import (
    BUNDLE_PREDICATE_TYPE_KEY,
    DECLARATIONS_PREDICATE_TYPE,
    build_declarations_statement,
    current_declarations,
    declarations_changed,
    may_carry_declarations,
)

NODE = {"endoflife": {"product": "nodejs"}}


def test_the_statement_names_the_placed_digest_and_carries_the_meta_shape() -> None:
    statement = build_declarations_statement(
        subject_name="reg.local/lib/node:22",
        subject_digest="sha256:abc",
        analyzers=NODE,
        attested_at="2026-12-18T00:00:00+00:00",
    )
    assert statement == {
        "_type": "https://in-toto.io/Statement/v1",
        "subject": [{"name": "reg.local/lib/node:22", "digest": {"sha256": "abc"}}],
        "predicateType": DECLARATIONS_PREDICATE_TYPE,
        "predicate": {"analyzers": NODE, "attested_at": "2026-12-18T00:00:00+00:00"},
    }


def test_the_most_recent_statement_wins() -> None:
    predicates: list[dict[str, Any]] = [
        {"analyzers": {"endoflife": {"product": "node"}}, "attested_at": "2026-12-17T00:00:00Z"},
        {"analyzers": NODE, "attested_at": "2026-12-18T00:00:00Z"},
        {"analyzers": {}, "attested_at": "2026-12-16T00:00:00Z"},
    ]
    assert current_declarations(predicates) == NODE


def test_a_predicate_that_does_not_parse_is_skipped() -> None:
    assert current_declarations([{"analyzers": "nodejs"}, {"attested_at": 3}]) is None
    assert current_declarations([]) is None
    # regis owns the type: a key knock does not write is ignored, not refused
    assert current_declarations([{"attested_at": "t", "by": "x"}]) == {}


@pytest.mark.parametrize(
    ("wanted", "current", "changed"),
    [
        ({}, None, False),  # never declared, nothing to declare
        (NODE, None, True),
        (NODE, NODE, False),
        (NODE, {"endoflife": {"product": "node"}}, True),
        ({}, NODE, True),  # retract
        ({}, {}, False),
    ],
)
def test_declarations_changed(
    wanted: dict[str, dict[str, str]], current: dict[str, dict[str, str]] | None, changed: bool
) -> None:
    assert declarations_changed(wanted, current) is changed


def test_a_referrer_names_its_predicate_type() -> None:
    assert may_carry_declarations([{}, {BUNDLE_PREDICATE_TYPE_KEY: DECLARATIONS_PREDICATE_TYPE}])
    assert not may_carry_declarations([{BUNDLE_PREDICATE_TYPE_KEY: "https://slsa.dev/x"}, {}])
