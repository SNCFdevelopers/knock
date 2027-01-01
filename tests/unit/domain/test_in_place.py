"""An image admitted where it was: what knock signs to say so, and which images it may be."""

from __future__ import annotations

import pytest

from knock.domain.in_place import (
    build_in_place_statement,
    in_place_report_json_schema,
    is_declared,
    says_in_place,
    split_digest_ref,
)
from knock.domain.placement_exception import read_exceptions

D = "sha256:" + "a" * 64


def test_the_statement_reads_back_and_is_no_exception() -> None:
    statement = build_in_place_statement(subject_name=f"reg.local/app@{D}", subject_digest=D)
    assert statement["subject"][0]["digest"] == {"sha256": "a" * 64}
    assert statement["predicate"] == {"attributes": [{"attribute": "ADMITTED_IN_PLACE"}]}
    assert says_in_place([statement["predicate"]])
    assert read_exceptions([statement["predicate"]]) == []


@pytest.mark.parametrize(
    "predicate",
    [None, {}, {"attributes": "x"}, {"attributes": [1, {"attribute": "PLACED_BY_EXCEPTION"}]}],
)
def test_another_statement_says_nothing_of_it(predicate: object) -> None:
    assert not says_in_place([predicate])


def test_only_a_digest_names_the_image() -> None:
    assert split_digest_ref(f"reg.local:5000/team/app@{D}") == ("reg.local:5000/team/app", D)
    for ref in ("reg.local/app:1", "reg.local/app", f"reg.local/app:1@{D}", f"app@{D}", D):
        assert split_digest_ref(ref) is None


def test_a_prefix_holds_whole_path_segments() -> None:
    assert is_declared("reg.local/apps/web", ["reg.local/apps"])
    assert is_declared("reg.local/apps/web", ["reg.local/apps/web"])
    assert is_declared("reg.local/apps/web", ["reg.local"])
    assert not is_declared("reg.local/apps-two/web", ["reg.local/apps"])
    assert not is_declared("reg.local/apps/web", [])


def test_the_schema_is_published() -> None:
    assert "attributes" in in_place_report_json_schema()["properties"]
