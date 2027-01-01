---
summary: >-
  Each plan, placement and rebuild emits an OpenTelemetry span, in the trace of the caller when there
  is one.
---

# Proposal

Issue served: SNCFdevelopers/knock#445.

## Why

- An operator reads logs to learn whether copies and rebuilds work.
- A run of knock cannot be linked to the run of the orchestrator that called it.

## What Changes

- `knock reconcile` and `knock promote` emit `knock plan`, `knock place` and `knock rebuild` spans.
- The standard OpenTelemetry variables turn them on. The SDK comes with the `otel` extra.

## Not in this change

- The gauges and spans of the scan pipeline (SNCFdevelopers/knock#446).
- Spans for `knock admit` and `knock sign-verdicts`.

## Impact

- Code: `ports/tracing.py`, `adapters/otel_tracer.py`, `config.py`, the reconcile and promote use
  cases and commands, `adapters/buildkit_cli.py`.
- Dependencies: `opentelemetry-api`; in the `otel` extra, `opentelemetry-sdk` and
  `opentelemetry-exporter-otlp-proto-http`.
- Docs: ADR 0080, a guide, the architecture model, the roadmap.
