"""TracerPort over OpenTelemetry (ADR 0080).

Only `opentelemetry-api` is always installed: without a configured endpoint its tracer does
nothing. The SDK and the OTLP exporter come with the `otel` extra and are imported when an endpoint
is set. Nothing here may change what knock does: a telemetry that cannot start or cannot be sent is
logged, and the run goes on.
"""

from __future__ import annotations

import importlib.metadata
import logging
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING

from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.trace import Span, Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

from knock.config import TelemetryConfig
from knock.ports.tracing import SpanName, SpanPort

if TYPE_CHECKING:
    from opentelemetry.sdk.trace import TracerProvider

_log = logging.getLogger(__name__)

FLUSH_TIMEOUT_S = 5.0


class _OtelSpan:
    def __init__(self, span: Span) -> None:
        self._span = span
        self._failed = False

    def set_digest(self, digest: str) -> None:
        self._span.set_attribute("oci.manifest.digest", digest)

    def set_outcome(self, outcome: str, reason: str | None = None) -> None:
        self._span.set_attribute("knock.outcome", outcome)
        if reason is not None:
            self._span.set_attribute("knock.withheld.reason", reason)

    def fail(self, error_type: str) -> None:
        # The type, never the message: a registry error may quote a signed URL.
        self._failed = True
        self._span.set_attribute("error.type", error_type)

    def end(self) -> None:
        self._span.set_status(Status(StatusCode.ERROR if self._failed else StatusCode.OK))
        self._span.end()


class OtelTracer:
    def __init__(
        self, provider: trace.TracerProvider, *, parent: dict[str, str] | None = None
    ) -> None:
        """`parent` holds the caller's `traceparent` and `tracestate`, if any."""
        self._provider = provider
        self._tracer = provider.get_tracer("knock", _version())
        # Every span hangs from this context, whichever worker thread opens it.
        self._context: Context = TraceContextTextMapPropagator().extract(
            parent or {}, context=Context()
        )

    @contextmanager
    def run(self, name: str) -> Iterator[SpanPort]:
        """The span of a whole command. The spans opened in the block are its children."""
        outer = self._context
        with self._open(name, {}) as span:
            self._context = trace.set_span_in_context(span._span, outer)
            try:
                yield span
            finally:
                self._context = outer

    @contextmanager
    def span(
        self,
        name: SpanName,
        *,
        policy: str,
        image: str | None = None,
        digest: str | None = None,
        tag: str | None = None,
        destination: str | None = None,
    ) -> Iterator[SpanPort]:
        attributes: dict[str, str | list[str] | None] = {
            "knock.policy.name": policy,
            "container.image.name": image,
            "container.image.tags": [tag] if tag is not None else None,
            "oci.manifest.digest": digest,
            "knock.destination": destination,
        }
        with self._open(name, {k: v for k, v in attributes.items() if v is not None}) as span:
            yield span

    @contextmanager
    def _open(self, name: str, attributes: dict[str, str | list[str]]) -> Iterator[_OtelSpan]:
        span = _OtelSpan(
            self._tracer.start_span(name, context=self._context, attributes=attributes)
        )
        try:
            yield span
        except BaseException as exc:
            span.fail(type(exc).__name__)
            raise
        finally:
            span.end()

    def close(self) -> None:
        """Send what is left, for `FLUSH_TIMEOUT_S` at most."""
        shutdown = getattr(self._provider, "shutdown", None)
        if shutdown is None:  # the no-op provider of the API
            return
        # A daemon thread: the SDK's own timeouts add up to far more when a collector hangs, and
        # one that is still trying must not hold the process.
        worker = threading.Thread(target=shutdown, daemon=True)
        worker.start()
        worker.join(FLUSH_TIMEOUT_S)
        if worker.is_alive():
            _log.warning("telemetry not fully sent after %s s, giving up", FLUSH_TIMEOUT_S)


def build_tracer(config: TelemetryConfig) -> OtelTracer:
    provider: trace.TracerProvider = trace.NoOpTracerProvider()
    if config.enabled:
        try:
            provider = _sdk_provider(config)
        except ImportError:
            _log.warning(
                "an OTLP endpoint is set but the OpenTelemetry SDK is not installed: no span is "
                "sent (pip install knock-oci[otel])"
            )
        except Exception as exc:
            _log.warning("telemetry is off, its configuration is invalid: %s", exc)
    return OtelTracer(provider, parent=config.parent)


def _sdk_provider(config: TelemetryConfig) -> TracerProvider:
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import OTELResourceDetector, Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    if config.protocol != "http/protobuf":
        raise ValueError(f"knock sends OTLP over http/protobuf only, not {config.protocol}")
    declared = OTELResourceDetector().detect().attributes
    # OTEL_SERVICE_NAME and OTEL_RESOURCE_ATTRIBUTES win, as everywhere else.
    attributes = dict(
        Resource.create(
            {"service.name": "knock", "service.version": _version(), **declared}
        ).attributes
    )
    if "service.instance.id" not in declared:
        # The SDK draws a random one per process. A scheduled command would be a new instance at
        # each run, and every metric derived from its spans a new series.
        attributes.pop("service.instance.id", None)
    provider = TracerProvider(resource=Resource(attributes), shutdown_on_exit=False)  # see `close`
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    return provider


def _version() -> str:
    try:
        return importlib.metadata.version("knock-oci")
    except importlib.metadata.PackageNotFoundError:
        return "0.1.0-dev"
