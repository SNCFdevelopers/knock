"""The reference Prometheus oracle (docs/examples/oracles/prometheus.py), against a stub API.

The stub answers the two queries the oracle sends: the coverage query (`count(` in it) and the
sighting query (`image_id=~` in it). A fake regctl, written per test, serves the manifest.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import urllib.parse
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

ORACLE = Path(__file__).parents[2] / "docs" / "examples" / "oracles" / "prometheus.py"
INDEX = "sha256:" + "a" * 64
PLATFORM = "sha256:" + "b" * 64
NOW = datetime.now(UTC)
SINCE = NOW - timedelta(days=15)


class Stub:
    def __init__(self) -> None:
        self.coverage: list[dict[str, Any]] = [{"metric": {}, "value": [0, str(SINCE.timestamp())]}]
        self.sighting: list[dict[str, Any]] = []
        self.status = "success"
        self.queries: list[str] = []
        self.authorization: str | None = None


@pytest.fixture
def prometheus() -> Iterator[tuple[str, Stub]]:
    stub = Stub()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length = int(self.headers["Content-Length"])
            query = urllib.parse.parse_qs(self.rfile.read(length).decode())["query"][0]
            stub.queries.append(query)
            stub.authorization = self.headers.get("Authorization")
            result = stub.coverage if "count(" in query else stub.sighting
            body: dict[str, Any] = {"status": stub.status, "data": {"result": result}}
            if stub.status != "success":
                body = {"status": "error", "errorType": "bad_data", "error": "parse error"}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *args: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}", stub
    server.shutdown()


def _regctl(tmp_path: Path, manifest: dict[str, Any] | None) -> Path:
    path = tmp_path / "regctl"
    if manifest is None:
        path.write_text("#!/bin/sh\necho 'unauthorized' >&2\nexit 1\n")
    else:
        body = tmp_path / "manifest.json"
        body.write_text(json.dumps(manifest))
        path.write_text(f'#!/bin/sh\necho "$@" >> {tmp_path}/regctl.log\ncat {body}\n')
    path.chmod(0o755)
    return path


INDEX_MANIFEST = {
    "mediaType": "application/vnd.oci.image.index.v1+json",
    "manifests": [{"digest": PLATFORM, "platform": {"architecture": "amd64", "os": "linux"}}],
}


def _run(
    url: str, regctl: Path, digest: str = INDEX, **env: str
) -> subprocess.CompletedProcess[str]:
    query = {
        "digest": digest,
        "image_ref": "registry.example:5000/team/app:1.2",
        "identity": {"policy": "app", "import": "v1", "variant": "default"},
        "since": SINCE.isoformat(),
    }
    return subprocess.run(
        [sys.executable, "-I", str(ORACLE)],
        input=json.dumps(query),
        capture_output=True,
        text=True,
        check=False,
        env={"PROMETHEUS_URL": url, "ORACLE_REGCTL": str(regctl), **env},
    )


def test_a_platform_manifest_sighting_counts_for_the_index(
    prometheus: tuple[str, Stub], tmp_path: Path
) -> None:
    url, stub = prometheus
    seen = NOW - timedelta(days=2)
    stub.sighting = [
        {"metric": {"namespace": "shop"}, "value": [0, str(seen.timestamp())]},
        {
            "metric": {"namespace": "admin"},
            "value": [0, str((seen - timedelta(days=1)).timestamp())],
        },
    ]
    r = _run(url, _regctl(tmp_path, INDEX_MANIFEST), PROMETHEUS_BEARER_TOKEN="t0k")

    assert r.returncode == 0, r.stderr
    answer = json.loads(r.stdout)
    assert abs(datetime.fromisoformat(answer["last_seen"]) - seen) < timedelta(seconds=1)
    assert answer["detail"] == "kube_pod_container_info in admin, shop (precision 5m)"
    assert f'image_id=~".*@({INDEX}|{PLATFORM})"' in stub.queries[1]
    assert stub.authorization == "Bearer t0k"
    assert (tmp_path / "regctl.log").read_text().split() == [
        "manifest",
        "get",
        "--format",
        "raw-body",
        f"registry.example:5000/team/app@{INDEX}",
    ]


def test_no_sighting_is_null(prometheus: tuple[str, Stub], tmp_path: Path) -> None:
    url, _ = prometheus
    single = {"mediaType": "application/vnd.oci.image.manifest.v1+json", "layers": []}
    r = _run(url, _regctl(tmp_path, single))
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["last_seen"] is None


def test_matchers_narrow_both_queries(prometheus: tuple[str, Stub], tmp_path: Path) -> None:
    url, stub = prometheus
    _run(url, _regctl(tmp_path, INDEX_MANIFEST), ORACLE_MATCHERS='cluster=~"prod-.*"')
    assert all('cluster=~"prod-.*"' in q for q in stub.queries)


@pytest.mark.parametrize(
    ("setup", "message"),
    [
        (lambda s: setattr(s, "coverage", []), "is kube-state-metrics scraped?"),
        (
            lambda s: setattr(
                s,
                "coverage",
                [{"metric": {}, "value": [0, str((NOW - timedelta(days=3)).timestamp())]}],
            ),
            "retention shorter than the idle window",
        ),
        (lambda s: setattr(s, "status", "error"), "bad_data: parse error"),
    ],
)
def test_missing_history_or_errors_fail_closed(
    prometheus: tuple[str, Stub], tmp_path: Path, setup: Any, message: str
) -> None:
    url, stub = prometheus
    setup(stub)
    r = _run(url, _regctl(tmp_path, INDEX_MANIFEST))
    assert r.returncode == 1
    assert message in r.stderr
    assert r.stdout == ""


def test_an_unreadable_manifest_fails_closed(prometheus: tuple[str, Stub], tmp_path: Path) -> None:
    url, _ = prometheus
    r = _run(url, _regctl(tmp_path, None))
    assert r.returncode == 1
    assert "unauthorized" in r.stderr


def test_a_malformed_digest_is_refused(prometheus: tuple[str, Stub], tmp_path: Path) -> None:
    url, stub = prometheus
    r = _run(url, _regctl(tmp_path, INDEX_MANIFEST), digest='sha256:a"|.*')
    assert r.returncode == 1
    assert stub.queries == []


def test_unreachable_prometheus_fails_closed(tmp_path: Path) -> None:
    r = _run("http://127.0.0.1:9", _regctl(tmp_path, INDEX_MANIFEST))
    assert r.returncode == 1
    assert "prometheus:" in r.stderr


def test_a_non_http_url_is_refused(tmp_path: Path) -> None:
    r = _run("file:///etc/passwd", _regctl(tmp_path, INDEX_MANIFEST))
    assert r.returncode == 1
    assert "expected an http or https URL" in r.stderr
