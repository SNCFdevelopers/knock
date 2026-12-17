"""`template.metadata.annotations`: what a policy may ask knock to stamp, and how it merges."""

from __future__ import annotations

from typing import Any

import jsonschema
import pytest
import yaml

from knock.domain.expand import expand_import
from knock.domain.mirror_policy import MirrorPolicy, mirror_policy_json_schema, parse_mirror_policy
from knock.domain.policy_merge import resolve_imports
from knock.errors import PolicyValidationError

PRODUCT = "io.regis.endoflife.product"
SOURCE = "org.opencontainers.image.source"
REGISTRY = {"registry": "docker.io", "repository": "library/node"}
GIT = {"url": "https://github.com/example/skill.git", "ref": "main"}


def _template(annotations: dict[str, Any]) -> dict[str, Any]:
    return {"metadata": {"annotations": annotations}}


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
        spec["template"] = _template(policy)
    if imported is not None:
        imp["template"] = _template(imported)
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
        ({PRODUCT: "nodejs"}, None, {PRODUCT: "nodejs"}),
        (None, {PRODUCT: "nodejs"}, {PRODUCT: "nodejs"}),
        (
            {PRODUCT: "nodejs", SOURCE: "https://github.com/nodejs/node"},
            {PRODUCT: "node-lts"},
            {PRODUCT: "node-lts", SOURCE: "https://github.com/nodejs/node"},
        ),
    ],
)
def test_the_import_overrides_the_policy_key_by_key(
    policy: dict[str, str] | None, imported: dict[str, str] | None, expected: dict[str, str]
) -> None:
    [resolved] = resolve_imports(_parse(_document(policy, imported)).spec)
    assert resolved.annotations == expected
    assert expand_import(resolved, ["1.0.0"]).annotations == expected


REFUSED = [
    "io.knock.policy",
    "org.opencontainers.image.base.name",
    "org.opencontainers.image.base.digest",
    "org.opencontainers.image.revision",
    "org.opencontainers.image.source.x",
    "com.example.team",
    "io.regis.",
    "io.regisfoo",
    "io.regis.a=b",
]


@pytest.mark.parametrize("key", REFUSED)
@pytest.mark.parametrize("level", ["policy", "imported"])
def test_refuses_a_key_outside_the_allowlist(key: str, level: str) -> None:
    document = _document(**{level: {key: "x"}})
    with pytest.raises(PolicyValidationError, match="cannot be set by a policy"):
        _parse(document)
    # editors and CI refuse it too, from the published schema
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(document, mirror_policy_json_schema())


def test_refuses_a_newline() -> None:
    with pytest.raises(PolicyValidationError, match="cannot be set by a policy"):
        _parse(_document({"io.regis.a\n": "x"}))
    with pytest.raises(PolicyValidationError, match="newline"):
        _parse(_document({PRODUCT: "node\njs"}))


def test_the_template_holds_annotations_only() -> None:
    document = _document({PRODUCT: "nodejs"})
    document["spec"]["template"]["metadata"]["labels"] = {"a": "b"}
    with pytest.raises(PolicyValidationError, match="labels"):
        _parse(document)


@pytest.mark.parametrize("level", ["policy", "imported"])
def test_a_git_source_refuses_a_declared_source(level: str) -> None:
    # knock fetched that repository itself: the URL is a fact it attests
    with pytest.raises(PolicyValidationError, match="git source"):
        _parse(_document(**{level: {SOURCE: "https://github.com/else/where"}}, git=True))


def test_a_git_source_accepts_the_other_keys() -> None:
    [resolved] = resolve_imports(_parse(_document({PRODUCT: "x"}, git=True)).spec)
    assert resolved.annotations == {PRODUCT: "x"}
