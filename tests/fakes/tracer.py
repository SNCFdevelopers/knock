from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from knock.ports.tracing import SpanName, SpanPort


@dataclass
class FakeSpan:
    name: str
    policy: str
    image: str | None
    digest: str | None
    tag: str | None
    destination: str | None
    outcome: str | None = None
    reason: str | None = None
    error: str | None = None

    def set_digest(self, digest: str) -> None:
        self.digest = digest

    def set_outcome(self, outcome: str, reason: str | None = None) -> None:
        self.outcome, self.reason = outcome, reason

    def fail(self, error_type: str) -> None:
        self.error = error_type


class FakeTracer:
    """Journals every span, in the order they end."""

    def __init__(self) -> None:
        self.spans: list[FakeSpan] = []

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
        span = FakeSpan(name, policy, image, digest, tag, destination)
        try:
            yield span
        except Exception as exc:
            span.fail(type(exc).__name__)
            raise
        finally:
            self.spans.append(span)

    def named(self, name: SpanName) -> list[FakeSpan]:
        return [s for s in self.spans if s.name == name]
