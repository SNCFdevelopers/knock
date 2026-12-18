"""`declarations`: what a policy declares for regis, and how the policy and its imports merge."""

from __future__ import annotations

from typing import Any

import jsonschema
import pytest
import yaml

from knock.domain.expand import expand_import
from knock.domain.mirror_policy import MirrorPolicy, mirror_policy_json_schema, parse_mirror_policy
from knock.domain.policy_merge import resolve_imports
from knock.errors import PolicyValidationError

REGISTRY = {"registry": "docker.io", "repository": "library/node"}
GIT = {"url": "https://github.com/example/skill.git", "ref": "main"}


def _document(
    policy: dict[str, Any] | None = None,
    imported: dict[str, Any] | None = None,
    *,
    git: bool = False,
) -> dict[str, Any]:
    imp: dict[str, Any] = {"name": "v", "tags": {}}
    spec: dict[str, Any] = {
        "artifactType": "skill" if git else "image",
        "source": GIT if git else REGISTRY,
        "imports": [imp],
    }
    if policy is not None:
        spec["declarations"] = {"analyzers": policy}
    if imported is not None:
        imp["declarations"] = {"analyzers": imported}
    return {
        "apiVersion": "knock.io/v1alpha1",
        "kind": "MirrorPolicy",
        "metadata": {"name": "node"},
        "spec": spec,
    }


def _parse(document: dict[str, Any]) -> MirrorPolicy:
    return parse_mirror_policy(yaml.safe_dump(document))


@pytest.mark.parametrize(
    ("policy", "imported", "expected"),
    [
        (None, None, {}),
        ({"endoflife": {"product": "nodejs"}}, None, {"endoflife": {"product": "nodejs"}}),
        (None, {"endoflife": {"product": "nodejs"}}, {"endoflife": {"product": "nodejs"}}),
        (
            {"endoflife": {"product": "nodejs", "cycle": "22"}, "scorecarddev": {"repo": "a"}},
            {"endoflife": {"product": "node-lts"}},
            {
                "endoflife": {"product": "node-lts", "cycle": "22"},
                "scorecarddev": {"repo": "a"},
            },
        ),
    ],
)
def test_the_import_overrides_the_policy_field_by_field(
    policy: dict[str, Any] | None, imported: dict[str, Any] | None, expected: dict[str, Any]
) -> None:
    document = _document(policy, imported)
    [resolved] = resolve_imports(_parse(document).spec)
    assert resolved.declarations == expected
    assert expand_import(resolved, ["1.0.0"]).declarations == expected
    jsonschema.validate(document, mirror_policy_json_schema())


@pytest.mark.parametrize(
    "analyzers",
    [
        {"EndOfLife": {"product": "x"}},
        {"endoflife": {"Product": "x"}},
        {"end.of.life": {"product": "x"}},
        {"endoflife": {"product": ""}},  # so an import cannot remove a policy's field
        {"endoflife": {"product": "x" * 1025}},
        {"endoflife": {"product": "node\njs"}},
        {"endoflife": {"product": 3}},
        {"endoflife": "nodejs"},
    ],
)
@pytest.mark.parametrize("level", ["policy", "imported"])
def test_refuses_a_name_or_a_value(analyzers: dict[str, Any], level: str) -> None:
    document = _document(**{level: analyzers})
    with pytest.raises(PolicyValidationError):
        _parse(document)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(document, mirror_policy_json_schema())


@pytest.mark.parametrize("level", ["policy", "imported"])
def test_a_git_source_refuses_declarations(level: str) -> None:
    with pytest.raises(PolicyValidationError, match="registry source"):
        _parse(_document(**{level: {"endoflife": {"product": "x"}}}, git=True))
