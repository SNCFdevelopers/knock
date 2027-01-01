"""Spans as a collector receives them: over HTTP, from the real SDK, for a whole command."""

from __future__ import annotations

import sys
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
from opentelemetry.proto.trace.v1.trace_pb2 import Span, Status
from typer.testing import CliRunner

import knock.adapters.otel_tracer as otel_tracer
from knock.adapters.otel_tracer import OtelTracer, build_tracer
from knock.cli.main import app
from knock.config import telemetry_from_env
from tests.integration.test_cli_reconcile import BOOM_POLICY, POLICY

TRACE = "0af7651916cd43dd8448eb211c80319c"
PARENT = "b7ad6b7169203331"
SECRET = "hunter2"


class Collector:
    def __init__(self, *, delay: float = 0) -> None:
        self.requests: list[ExportTraceServiceRequest] = []
        collector = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                import gzip

                body = self.rfile.read(int(self.headers["Content-Length"]))
                if self.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                time.sleep(delay)
                collector.requests.append(ExportTraceServiceRequest.FromString(body))
                self.send_response(200)
                self.end_headers()

            def log_message(self, *args: Any) -> None:
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self._server.block_on_close = False
        self.endpoint = f"http://127.0.0.1:{self._server.server_port}"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    @property
    def spans(self) -> list[Span]:
        return [
            s
            for r in self.requests
            for rs in r.resource_spans
            for ss in rs.scope_spans
            for s in ss.spans
        ]

    @property
    def resource(self) -> dict[str, str]:
        return _attributes(self.requests[0].resource_spans[0].resource)


def _attributes(carrier: Any) -> dict[str, str]:
    return {a.key: a.value.string_value for a in carrier.attributes}


@pytest.fixture()
def collector() -> Iterator[Collector]:
    c = Collector()
    yield c
    c.close()


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path) -> None:
    import os

    for name in os.environ:
        if name.startswith("OTEL_") or name in ("TRACEPARENT", "TRACESTATE"):
            monkeypatch.delenv(name)
    registries = f'{{"only": {{"host": "harbor.corp", "username": "r", "password": "{SECRET}"}}}}'
    monkeypatch.setenv("KNOCK_REGISTRIES", registries)
    monkeypatch.setenv("KNOCK_SBOM_FORMATS", '["spdx-json"]')
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")


def _reconcile(tmp_path: Path, *policies: str) -> Any:
    for i, policy in enumerate(policies):
        (tmp_path / f"{i}.yml").write_text(policy)
    return CliRunner().invoke(app, ["reconcile", str(tmp_path)])


def test_the_spans_join_the_trace_of_the_caller(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, collector: Collector
) -> None:
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", collector.endpoint)
    monkeypatch.setenv("TRACEPARENT", f"00-{TRACE}-{PARENT}-01")
    monkeypatch.setenv("KNOCK_MAX_CONCURRENCY", "4")
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "apply-fail-boom")
    result = _reconcile(tmp_path, POLICY, BOOM_POLICY)
    assert result.exit_code == 2, result.output

    [run] = [s for s in collector.spans if s.name == "knock reconcile"]
    assert run.parent_span_id.hex() == PARENT
    assert {s.trace_id.hex() for s in collector.spans} == {TRACE}
    children = [s for s in collector.spans if s is not run]
    assert {s.parent_span_id for s in children if s.name != run.name} == {run.span_id}

    [placed] = [s for s in collector.spans if s.name == "knock place"]
    attributes = _attributes(placed)
    assert placed.status.code == Status.STATUS_CODE_OK
    assert attributes["knock.policy.name"] == "redis"
    assert attributes["container.image.name"] == "docker.io/library/redis"
    assert attributes["oci.manifest.digest"].startswith("sha256:")
    assert attributes["knock.destination"] == "harbor.corp/lib/redis:7.2.0"
    assert attributes["knock.outcome"] == "imported"

    [failed] = [s for s in collector.spans if _attributes(s).get("knock.policy.name") == "boom"]
    assert (failed.name, failed.status.code) == ("knock plan", Status.STATUS_CODE_ERROR)
    assert _attributes(failed)["error.type"] == "RegctlError"
    assert run.status.code == Status.STATUS_CODE_ERROR


def test_no_secret_and_no_error_text_leaves_in_a_span(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, collector: Collector
) -> None:
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", collector.endpoint)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "fail")
    _reconcile(tmp_path, POLICY)
    assert collector.spans
    assert not any(s.status.message or s.events for s in collector.spans)
    sent = b"".join(r.SerializeToString() for r in collector.requests)
    assert SECRET.encode() not in sent and b"simulated failure" not in sent


def test_without_a_caller_the_run_is_its_own_trace(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, collector: Collector
) -> None:
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", collector.endpoint)
    monkeypatch.setenv("OTEL_RESOURCE_ATTRIBUTES", "service.instance.id=prod")
    _reconcile(tmp_path, POLICY)
    [root] = [s for s in collector.spans if not s.parent_span_id]
    assert root.name == "knock reconcile"
    assert {s.trace_id for s in collector.spans} == {root.trace_id}
    assert collector.resource["service.name"] == "knock"
    assert collector.resource["service.version"]
    assert collector.resource["service.instance.id"] == "prod"


def test_a_run_invents_no_instance(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, collector: Collector
) -> None:
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", collector.endpoint)
    monkeypatch.delenv("OTEL_RESOURCE_ATTRIBUTES", raising=False)
    _reconcile(tmp_path, POLICY)
    assert collector.resource["service.name"] == "knock"
    assert "service.instance.id" not in collector.resource


@pytest.mark.parametrize("scenario", ["default", "fail"])
@pytest.mark.parametrize(
    "telemetry", ["refused", "silent", "bad protocol", "bad timeout", "no sdk"]
)
def test_telemetry_never_changes_what_knock_does(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, scenario: str, telemetry: str
) -> None:
    monkeypatch.setattr(otel_tracer, "FLUSH_TIMEOUT_S", 0.3)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", scenario)
    log = tmp_path / "regctl.log"
    policies = tmp_path / "policies"
    policies.mkdir()

    def run() -> tuple[int, str, list[str]]:
        log.write_text("")
        monkeypatch.setenv("FAKE_REGCTL_LOG", str(log))
        result = _reconcile(policies, POLICY)
        calls = [c for c in log.read_text().splitlines() if c.startswith(("image copy", "tag"))]
        return result.exit_code, result.stdout, calls

    without = run()
    silent = Collector(delay=3)
    endpoint = silent.endpoint if telemetry == "silent" else "http://127.0.0.1:1"
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", endpoint)
    if telemetry == "bad protocol":
        monkeypatch.setenv("OTEL_EXPORTER_OTLP_PROTOCOL", "grpc")
    if telemetry == "bad timeout":
        monkeypatch.setenv("OTEL_EXPORTER_OTLP_TIMEOUT", "soon")
    if telemetry == "no sdk":
        monkeypatch.setitem(sys.modules, "opentelemetry.sdk.trace", None)
    started = time.monotonic()
    assert run() == without
    assert time.monotonic() - started < 2.5
    silent.close()


@pytest.mark.parametrize(
    ("env", "enabled"),
    [
        ({}, False),
        ({"OTEL_EXPORTER_OTLP_ENDPOINT": ""}, False),
        ({"OTEL_EXPORTER_OTLP_ENDPOINT": "http://c:4318"}, True),
        ({"OTEL_EXPORTER_OTLP_TRACES_ENDPOINT": "http://c:4318/v1/traces"}, True),
        ({"OTEL_EXPORTER_OTLP_ENDPOINT": "http://c:4318", "OTEL_SDK_DISABLED": "true"}, False),
        ({"OTEL_EXPORTER_OTLP_ENDPOINT": "http://c:4318", "OTEL_TRACES_EXPORTER": "none"}, False),
    ],
)
def test_only_the_standard_variables_turn_it_on(
    monkeypatch: pytest.MonkeyPatch, env: dict[str, str], enabled: bool
) -> None:
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    assert telemetry_from_env().enabled is enabled


def test_an_unreadable_traceparent_starts_a_trace(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRACEPARENT", "not-a-trace")
    tracer = build_tracer(telemetry_from_env())
    assert isinstance(tracer, OtelTracer)
    with tracer.run("knock reconcile"), tracer.span("knock plan", policy="p"):
        pass
    tracer.close()
