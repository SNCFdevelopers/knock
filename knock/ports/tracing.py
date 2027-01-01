"""Tracing port: one span per plan, placement and rebuild, for whoever runs knock.

The status of a span says whether knock worked, never what it decided: an operation withheld for
want of an accepted verdict is a success (ADR 0080). A span carries names and digests only. Error
messages stay in the log: a registry's may quote a signed URL.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from typing import Literal, Protocol

SpanName = Literal["knock plan", "knock place", "knock rebuild"]


class SpanPort(Protocol):
    def set_digest(self, digest: str) -> None:
        """Name the image by digest, once it is known."""
        ...

    def set_outcome(self, outcome: str, reason: str | None = None) -> None:
        """What became of the operation, and why when it was withheld."""
        ...

    def fail(self, error_type: str) -> None:
        """The tool did not work: the span ends in error."""
        ...


class TracerPort(Protocol):
    """`span` MAY be called concurrently from several worker threads."""

    def span(
        self,
        name: SpanName,
        *,
        policy: str,
        image: str | None = None,
        digest: str | None = None,
        tag: str | None = None,
        destination: str | None = None,
    ) -> AbstractContextManager[SpanPort]:
        """Open a span. `image` is the repository `digest` was read in, without a tag. An
        exception that leaves the block ends the span in error, and goes on."""
        ...


class _NoSpan:
    def set_digest(self, digest: str) -> None:
        pass

    def set_outcome(self, outcome: str, reason: str | None = None) -> None:
        pass

    def fail(self, error_type: str) -> None:
        pass


class NoTracer:
    """The default of every use case: nobody listens."""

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
        yield _NoSpan()


NO_TRACER = NoTracer()


@contextmanager
def plan_failures(
    tracer: TracerPort, *, policy: str, image: str | None = None, destination: str | None = None
) -> Iterator[None]:
    """A `knock plan` span, only when the block fails. For the reads made before any image is
    known, such as a tag listing: on success, the span of each image tells the rest."""
    try:
        yield
    except Exception as exc:
        with tracer.span("knock plan", policy=policy, image=image, destination=destination) as span:
            span.fail(type(exc).__name__)
        raise
