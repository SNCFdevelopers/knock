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

SOURCE = "org.opencontainers.image.source"
NODE = "https://github.com/nodejs/node"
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
        ({SOURCE: NODE}, None, {SOURCE: NODE}),
        (None, {SOURCE: NODE}, {SOURCE: NODE}),
        (
            {SOURCE: NODE},
            {SOURCE: "https://github.com/nodejs/lts"},
            {SOURCE: "https://github.com/nodejs/lts"},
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
    "io.regis.endoflife.product",
    "io.regisfoo",
    "io.regis",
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


def test_refuses_a_key_that_ends_with_a_newline() -> None:
    with pytest.raises(PolicyValidationError, match="cannot be set by a policy"):
        _parse(_document({SOURCE + "\n": NODE}))


def test_sends_a_regis_key_to_the_declarations() -> None:
    with pytest.raises(PolicyValidationError, match=r"declarations\.analyzers"):
        _parse(_document({"io.regis.endoflife.product": "nodejs"}))


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        (SOURCE, "", "at least 1 character"),  # so an import cannot remove a policy's key
        (SOURCE, "https://" + "x" * 1017, "at most 1024 characters"),
        (SOURCE, NODE + "\x00", "control character"),
        (SOURCE, NODE + "\x1b[31m", "control character"),
        (SOURCE, NODE + "\x85", "control character"),
        (SOURCE, "nodejs", "https://"),
        (SOURCE, "http://github.com/nodejs/node", "https://"),
        (SOURCE, "https://", "https://"),
        (SOURCE, "https://github.com/nodejs/node more", "https://"),
    ],
)
@pytest.mark.parametrize("level", ["policy", "imported"])
def test_refuses_a_value(key: str, value: str, message: str, level: str) -> None:
    document = _document(**{level: {key: value}})
    with pytest.raises(PolicyValidationError, match=message):
        _parse(document)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(document, mirror_policy_json_schema())


def test_accepts_the_values_at_the_limits() -> None:
    annotations = {SOURCE: "https://" + "é" * 1016}
    document = _document(annotations)
    [resolved] = resolve_imports(_parse(document).spec)
    assert resolved.annotations == annotations
    jsonschema.validate(document, mirror_policy_json_schema())


def test_the_template_holds_annotations_only() -> None:
    document = _document({SOURCE: NODE})
    document["spec"]["template"]["metadata"]["labels"] = {"a": "b"}
    with pytest.raises(PolicyValidationError, match="labels"):
        _parse(document)


@pytest.mark.parametrize("level", ["policy", "imported"])
def test_a_git_source_refuses_a_declared_source(level: str) -> None:
    # knock fetched that repository itself: the URL is a fact it attests
    with pytest.raises(PolicyValidationError, match="git source"):
        _parse(_document(**{level: {SOURCE: "https://github.com/else/where"}}, git=True))
