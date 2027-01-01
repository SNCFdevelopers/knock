# Design

## Context

`KNOCK_USAGE_ORACLE_CMD` names one command, answering `{"last_seen", "detail"}`. Any failure
means "in use" for `purge` and "unknown" for `uske census`. The Prometheus example covers
Kubernetes only.

## Decisions

### D1. A sighting is an OpenTelemetry resource, read as the conventions define it

knock reads OTLP JSON: logs, metrics or entity events, whatever the operator's Collector exports.
A record is a sighting when its resource names an image:

| Attribute | Stability | Use |
|-----------|-----------|-----|
| `container.image.repo_digests` | Stable | exact: `<repository>@sha256:…` |
| `oci.manifest.digest` | Development | exact |
| `container.image.id` | Development | exact when it equals a digest knock knows |
| `container.image.name`, `container.image.tags` | Stable | approximate |

The record's own timestamp is `seen_at`. Production is a filter on resource attributes in the
source's configuration, for example `deployment.environment.name: production`.

### D2. Digests are expanded to every form a runtime reports

knock reads the index once through `RegistryPort`, then matches the index digest, each platform
manifest and each platform config. The kubelet can report a platform digest (checked on
containerd 2, 2026-12-20). The Collector's `docker_stats` receiver reports `container.image.id`,
which is a config digest, or the index digest with Docker's containerd image store.

### D3. An approximate sighting counts as seen

A tag can move. Counting it can only spare an image or warn a team too many. Ignoring it could
purge an image that runs. The answer carries `"approximate": true`.

### D4. Silence fails, per source

Each `otlp-file` source declares `max_staleness`. The answer fails when its newest sighting is
older than that, or when its oldest is newer than `since`. A `command` source carries its own
checks.

### D5. A package that can leave knock

The verb lives in knock for now: knock owns the contract, and its image carries regctl. The
`usage` package imports only the registry port. Moving it to a product of its own is a move.

## Risks

- **Read cost.** Every query reads every file. An internal cache, newest sighting per key, is
  rebuilt when files change. It is not a contract.
- **Docker hosts without a digest.** Until `docker_stats` reports `repo_digests`, a host on the
  classic image store gives a config digest: exact, but only after expansion (D2).
