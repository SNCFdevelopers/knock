---
summary: >-
  knock answers the usage-oracle contract itself, from several sources: files of observations in
  one shared format (CSV or JSONL), and commands that already speak the contract. It keeps the
  newest sighting and fails when a source is stale.
---

# Proposal

## Why

- An image runs in Kubernetes, in Docker on virtual machines, and elsewhere. Each runtime reports
  usage its own way, sometimes as a CSV export. One query on one backend cannot answer "when was
  this digest last seen in production".
- `knock purge`, `uske census` and, next, uske dt-sync ask the same question. They need one
  answer, not one oracle each.
- A source that stops reporting must not read as an idle fleet. `purge` would delete images
  that still run.

## What Changes

- A published **observation** format: one line per sighting, with `digest` or `image_ref`,
  `where`, `seen_at`. CSV with a header, or JSONL. Its JSON Schema is derived from the model.
- A new verb, `knock usage answer`, speaks the oracle contract on stdin and stdout. Operators set
  `KNOCK_USAGE_ORACLE_CMD="knock usage answer"`.
- `KNOCK_USAGE_SOURCES` lists the sources: `file` (a directory of observation files) and
  `command` (any oracle, such as `docs/examples/oracles/prometheus.py`).
- The answer keeps the newest sighting across sources. It matches the index digest and each of
  its platform manifests.
- A sighting known only by `image_ref` is **approximate**: it counts as seen, and the answer says
  so.
- Each source declares `max_staleness`. A stale source, or one whose history starts after
  `since`, fails the whole answer.
- Example collectors: Docker hosts (`docker inspect`, `RepoDigests`) and a CSV converter.

## Not in this change

- Moving files from hosts to knock (S3, scp, a shared volume): the operator's choice.
- The `in-service` tag in Dependency-Track: uske dt-sync, a later change there.
- Pruning old observation files.

## Impact

- Code: a `usage` domain module, a file source adapter, a composite use case, the `usage` CLI
  verb, `config.py`.
- Docs: the how-to on purging tags, a reference page for the format, an ADR, the architecture
  model (a new external system, the usage collectors).
- uske census and dt-sync keep calling `KNOCK_USAGE_ORACLE_CMD`: no change on their side.
