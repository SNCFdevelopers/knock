from __future__ import annotations

from pathlib import Path

import pytest

from knock.errors import BuildkitError
from knock.ports.image_builder import BuildRequest
from tests.fakes.image_builder import FakeImageBuilder


def _request(tmp_path: Path, *, push: bool) -> BuildRequest:
    df = tmp_path / "Dockerfile"
    df.write_text("FROM scratch\n")
    return BuildRequest(dockerfile_path=df, context_dir=tmp_path, image_ref="reg/x:1", push=push)


def test_push_defaults_to_true_and_is_journaled(tmp_path: Path) -> None:
    builder = FakeImageBuilder()
    builder.build_and_push(_request(tmp_path, push=True))
    builder.build_and_push(_request(tmp_path, push=False))
    assert [r.push for r in builder.requests] == [True, False]
    assert BuildRequest(dockerfile_path=tmp_path, context_dir=tmp_path, image_ref="r").push


def test_fail_probe_fails_only_the_builds_that_export_nothing(tmp_path: Path) -> None:
    builder = FakeImageBuilder(fail_probe=True)
    builder.build_and_push(_request(tmp_path, push=True))
    with pytest.raises(BuildkitError):
        builder.build_and_push(_request(tmp_path, push=False))
    assert [r.push for r in builder.requests] == [True]
