# Purge unused tags

`knock purge` is the shipped reference implementation of the reaper role introduced by
[delegated tag deletion (ADR 0012)](../architecture/decisions/0012-delegated-tag-deletion.md).
It is isolated behind its own `UsageOraclePort` and is fully replaceable — if you already
have a reaper, `deletionMode: mark` still works; just don't run `knock purge`.

(For *why* knock marks instead of deleting, see
[the deletion & retention model](../explanation/deletion-and-retention.md).)

## The lifecycle of a purged tag

1. A tag falls out of its policy selection (e.g. a version is removed from the semver range).
   With `deletionMode: mark`, `knock reconcile` attaches a `pending-deletion` OCI referrer to
   the tag instead of hard-deleting it. The digest is unchanged and the tag stays pullable.

2. Run `knock purge` in **dry-run mode** (the default — no deletes happen):

   ```bash
   uv run knock purge
   # protect  myimage:old-tag  reason=prod_sighting  last_seen=2026-06-12T14:05:00Z
   ```

   While the tag's digest is still seen in production (within `KNOCK_PURGE_MIN_IDLE_DAYS`),
   purge reports it as `protect` — nothing is removed.

3. After `KNOCK_PURGE_MIN_IDLE_DAYS` pass with no production sighting, a subsequent dry run
   shows the tag as `purge`:

   ```bash
   uv run knock purge
   # purge  myimage:old-tag  idle_since=2026-06-06T14:05:00Z
   ```

4. Apply the purge (removes the tag and clears the `pending-deletion` mark):

   ```bash
   uv run knock purge --apply
   # purge  myimage:old-tag  [deleted]
   ```

> [!WARNING]
> An upgrade can widen what `--apply` deletes. knock now reads every page of the catalog
> ([ADR 0065](../architecture/decisions/0065-audit-a-registry-in-shards.md)). On a registry that pages
> its catalog by default (not Harbor), it used to read only the first page. Set
> `KNOCK_DRY_RUN_DELETIONS=true` before you upgrade, read one dry run, then unset it.

## Fail-closed

If the usage oracle errors, times out, or returns an unparseable answer for a candidate,
`knock purge` treats that candidate as **still in use**: it protects the tag (never deletes it)
and continues to the next candidate. A flaky oracle can therefore only ever *spare* tags, never
trigger a mass purge of potentially live images. (If `KNOCK_USAGE_ORACLE_CMD` is not configured
at all, purge refuses to start — exit 3 — rather than run blind.)

## The oracle is replaceable

Set `KNOCK_USAGE_ORACLE_CMD` to any executable that speaks the contract: reads a JSON object
from stdin (`{"digest","image_ref","identity","since"}`) and writes
`{"last_seen": "<ISO timestamp or null>"}` to stdout. Two examples ship with knock:

| Oracle | Reads | State |
|--------|-------|-------|
| [`oracles/prometheus.py`](../examples/oracles/prometheus.py) | `kube_pod_container_info` from kube-state-metrics, through the Prometheus API | Reference, tested |
| [`oracles/datadog.sh`](../examples/oracles/datadog.sh) | The Datadog API | Sketch: adapt the call to your setup |

The Prometheus oracle matches the digest knock sends *and* every platform manifest of its index.
The kubelet reports the digest the runtime pulled, which is the platform manifest's when someone
pulled by that digest. The oracle also fails closed when kube-state-metrics is absent, or when
the history starts after the idle window does. Set `PROMETHEUS_URL`, and `ORACLE_MATCHERS` to
say which clusters count as production, for example `cluster=~"prod-.*"`.

## Required config

```bash
export KNOCK_PURGE_MIN_IDLE_DAYS=7          # idle window before a tag is eligible
export KNOCK_USAGE_ORACLE_CMD=docs/examples/oracles/prometheus.py
export PROMETHEUS_URL=http://prometheus.monitoring:9090
export ORACLE_MATCHERS='cluster=~"prod-.*"'   # what counts as production
```

Both variables are required; missing either raises a `ConfigError` (exit code 3) before
touching the registry.
