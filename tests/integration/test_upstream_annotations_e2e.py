"""What an upstream says under `io.regis.*` never reaches what knock places.

Drives the real regctl over `ocidir://`, like test_skill_intake_e2e.py: whether `image mod`
deletes on the index and on every platform manifest is regctl's behaviour, which a fake cannot show.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from knock.adapters.regctl_cli import RegctlAdapter

REGCTL = shutil.which("regctl")
pytestmark = pytest.mark.skipif(REGCTL is None, reason="regctl not on PATH")

PRODUCT = "io.regis.endoflife.product"
MANIFEST = "application/vnd.oci.image.manifest.v1+json"
INDEX = "application/vnd.oci.image.index.v1+json"


def _blob(layout: Path, content: dict[str, Any]) -> dict[str, Any]:
    raw = json.dumps(content).encode()
    digest = hashlib.sha256(raw).hexdigest()
    blobs = layout / "blobs" / "sha256"
    blobs.mkdir(parents=True, exist_ok=True)
    (blobs / digest).write_bytes(raw)
    return {"digest": f"sha256:{digest}", "size": len(raw)}


def _image(layout: Path, arch: str, annotations: dict[str, str]) -> dict[str, Any]:
    config = _blob(
        layout,
        {
            "os": "linux",
            "architecture": arch,
            "config": {},
            "rootfs": {"type": "layers", "diff_ids": []},
        },
    )
    manifest = {
        "schemaVersion": 2,
        "mediaType": MANIFEST,
        "config": {"mediaType": "application/vnd.oci.image.config.v1+json", **config},
        "layers": [],
        "annotations": annotations,
    }
    return {
        "mediaType": MANIFEST,
        **_blob(layout, manifest),
        "platform": {"os": "linux", "architecture": arch},
    }


def _tag(layout: Path, descriptor: dict[str, Any]) -> str:
    (layout / "oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}')
    ref = {**descriptor, "annotations": {"org.opencontainers.image.ref.name": "up"}}
    (layout / "index.json").write_text(json.dumps({"schemaVersion": 2, "manifests": [ref]}))
    return f"ocidir://{layout}@{descriptor['digest']}"


def _manifest(ref: str) -> dict[str, Any]:
    assert REGCTL is not None
    args = [REGCTL, "manifest", "get", ref, "--format", "{{json .}}"]
    out = subprocess.run(args, check=True, capture_output=True, text=True).stdout
    parsed: dict[str, Any] = json.loads(out)
    return parsed


def test_an_index_and_its_platforms_lose_the_upstream_values(tmp_path: Path) -> None:
    layout = tmp_path / "oci"
    amd64 = _image(layout, "amd64", {PRODUCT: "upstream", "io.regis.child": "x", "keep": "amd64"})
    arm64 = _image(layout, "arm64", {"keep": "arm64"})
    index = {
        "schemaVersion": 2,
        "mediaType": INDEX,
        "manifests": [amd64, arm64],
        # the last key: asking regctl to delete it would set `io.regis.forged` to `x`
        "annotations": {
            PRODUCT: "upstream",
            "io.regis.b": "x",
            "keep": "i",
            "io.regis.forged=x": "",
        },
    }
    ref = _tag(layout, {"mediaType": INDEX, **_blob(layout, index)})

    RegctlAdapter().annotate(
        ref, {PRODUCT: "declared"}, publish_as=f"ocidir://{layout}:out", drop_prefix="io.regis."
    )

    placed = _manifest(f"ocidir://{layout}:out")
    assert placed["annotations"] == {PRODUCT: "declared", "keep": "i", "io.regis.forged=x": ""}
    children = [_manifest(f"ocidir://{layout}@{m['digest']}") for m in placed["manifests"]]
    assert [c["annotations"] for c in children] == [{"keep": "amd64"}, {"keep": "arm64"}]
    # a platform with nothing to drop keeps its digest, so what refers to it still does
    assert placed["manifests"][1]["digest"] == arm64["digest"]


def test_a_single_platform_image_loses_the_upstream_values(tmp_path: Path) -> None:
    layout = tmp_path / "oci"
    ref = _tag(layout, _image(layout, "amd64", {PRODUCT: "upstream", "io.regis.b": "x", "k": "v"}))

    RegctlAdapter().annotate(
        ref, {PRODUCT: "declared"}, publish_as=f"ocidir://{layout}:out", drop_prefix="io.regis."
    )

    assert _manifest(f"ocidir://{layout}:out")["annotations"] == {PRODUCT: "declared", "k": "v"}
