---
summary: >-
  knock answers the usage-oracle contract from what the operator already has: OpenTelemetry
  signals that name images with the semantic conventions, read from OTLP JSON files, and commands
  that already speak the contract. No observation format of knock's own.
---

# Proposal

## Why

- Images run in Kubernetes, in Docker on virtual machines and elsewhere. Who knows what runs
  where depends on the operator: an OpenTelemetry backend, Datadog, a CMDB, a CSV export.
- `knock purge`, `uske census` and, next, uske dt-sync ask the same question. They need one
  answer, whatever the operator has.
- OpenTelemetry already names an image in a running container: `container.image.repo_digests`
  and `container.image.name` are stable semantic conventions. knock invents no format.
- A source that stops reporting must not read as an idle fleet.

## What Changes

- A new verb, `knock usage answer`, speaks the oracle contract on stdin and stdout. Operators
  set `KNOCK_USAGE_ORACLE_CMD="knock usage answer"`.
- `KNOCK_USAGE_SOURCES` lists two kinds of source:
  - `otlp-file`: a directory of OTLP JSON files, as the Collector's `file` exporter writes them;
  - `command`: any oracle, such as `docs/examples/oracles/prometheus.py`, or an adapter to a
    CMDB or Datadog.
- The answer keeps the newest sighting across sources. It matches the index digest, its
  platform manifests and their configs.
- A sighting known by name and tag only is **approximate**: it counts as seen, and the answer
  says so.
- A stale source, or one whose history starts after `since`, fails the whole answer.
- Examples: a Collector configuration for Kubernetes (`k8sattributes`), for Docker
  (`docker_stats`), and for a CSV export (`filelog` with `csv_parser`).

## Not in this change

- Storing an inventory: knock reads what the operator's tools already hold.
- `container.image.repo_digests` in the Collector's `docker_stats` receiver: an upstream
  contribution, proposed separately.
- The `in-service` tag in Dependency-Track: uske dt-sync, a later change there.

## Impact

- Code: a `usage` package that imports nothing from knock's domain, so that it can leave knock
  as a product of its own; the `usage` CLI verb; `config.py`.
- Docs: the how-to on purging tags, the Collector examples, an ADR, the architecture model.
