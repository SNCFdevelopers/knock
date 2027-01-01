# 80. Trace operations with OpenTelemetry

Date: 2027-01-01

## Status

Proposed.

## Context

knock exported no telemetry. An operator read logs to learn whether copies and rebuilds worked, and
could not link them to the orchestrator's run. regis, uske and knock follow one telemetry contract:
OpenTelemetry, with no assumed backend.

knock is a batch job. A counter would start again from zero at each run, so counts and durations come
from spans.

## Decision

- **Each plan, placement and rebuild emits a span.** They hang from a span of the run, which joins the
  trace that `TRACEPARENT` names.
- **One span per operation.** A rebuilt image has a `knock rebuild` and no `knock place`, so a count
  of spans is a count of operations.
- **The status tells the tool's health, never the verdict.** An operation withheld for want of an
  accepted verdict is `OK`. Any other operation that the run report calls failed is `ERROR`.
- **The digest is the one that was judged**: the source's for `reconcile`, the staged one for
  `promote`. regis names the same digest, so the spans of both tools can be joined.
- **A span carries names and digests, and the class of an error.** The message stays in the log: a
  registry may quote a signed URL in it. A git URL is not sent, as it may carry a token.
- **Only the standard variables turn it on.** `opentelemetry-api` is a dependency and does nothing
  alone. The SDK and the exporter are the `otel` extra, which the runtime image includes.
- **Telemetry never changes a run.** What cannot start or be sent is logged. The last export has
  5 seconds.
- **buildctl does not see these variables.** It reads them too. It would send its command line and
  error text, and it refuses to build on a protocol it does not know.
- **The use cases see a port, `TracerPort`**, as for every other dependency.

Set aside:

- The OpenTelemetry API in the use cases. It is neutral, but the layer rule has no exception today,
  and a port keeps what a span may carry in one place.
- A rebuild inside a placement. One failure would count twice.
- OTLP over gRPC. It adds a large binary dependency, and a collector accepts both.

## Consequences

- An image a policy selects has a span at each run, even when nothing changes. On a large fleet,
  sample in the collector, after the counts.
- `knock admit`, `knock sign-verdicts` and the scan pipeline emit nothing yet.
- The exporter brings `requests`, and with it `certifi`, under MPL-2.0. The runtime image already
  held a package under that licence, Alpine's `ca-certificates`.

Full change: [openspec/changes/trace-operations](../../../openspec/changes/trace-operations/proposal.md).
