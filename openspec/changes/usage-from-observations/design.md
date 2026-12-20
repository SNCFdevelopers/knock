# Design

## Context

`KNOCK_USAGE_ORACLE_CMD` names one command. Its answer is `{"last_seen", "detail"}`, and any
failure means "in use" for `purge` and "unknown" for `uske census`. The Prometheus example in
`docs/examples/oracles/` covers Kubernetes only.

## Decisions

### D1. An observation is a sighting, not an inventory

A line says "this image ran there at that time". A collector appends lines, or writes a dated
file per run. knock never needs a full snapshot, so a partial run loses nothing it already wrote.

| Field | Required | Meaning |
|-------|----------|---------|
| `digest` | one of the two | `sha256:…` the runtime reports, index or platform |
| `image_ref` | one of the two | `registry/repository:tag`, when the digest is unknown |
| `where` | yes | free text: host, cluster, namespace |
| `seen_at` | yes | ISO-8601 with a time zone |

### D2. An approximate sighting counts as seen

A tag can move. A sighting by `image_ref` alone may name another digest. Counting it as seen can
only spare an image or over-report a team; ignoring it could purge a running image. The answer
carries `"approximate": true` when its newest sighting matched by tag only.

### D3. Silence fails, per source

Each source declares `max_staleness`, for example `2d`. The answer fails when, in any source:

1. the newest observation is older than `max_staleness`;
2. or the oldest observation is newer than `since`, so the window is not covered.

A `command` source is trusted on its own checks, as the Prometheus oracle makes them.

### D4. Digests are expanded once

The answer reads the index from the registry through `RegistryPort` and matches every platform
manifest. The Prometheus example does the same on its side; a sighting found twice is harmless.

### D5. knock hosts the composite, as a verb

The contract stays a command, so uske needs no change. The verb lives in knock because knock owns
the contract and the runtime image already carries regctl. Files are read from a local path: a
volume, a synced bucket, a cron's output.

## Risks

- **Read cost.** Every query reads every file of every source. A large fleet needs files trimmed
  to the longest idle window. Pruning is left out of this change.
- **Clock skew** on hosts shifts `seen_at`. `max_staleness` should be days, not minutes.
