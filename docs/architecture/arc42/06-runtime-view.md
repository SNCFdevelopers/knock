# Runtime View

## Reconcile — plan then apply

`reconcile_policies(...)` (in `use_cases/reconcile.py`) is the orchestrator. It is
**plan-then-apply**, **fail-fast on planning**, **idempotent**, **per-policy isolated**, and
**dry-runnable**.

1. **Plan (no mutation).** Per policy: list source tags → `resolve_imports` (merge defaults) →
   `expand_import` (regex/semver selection, alias + variant `suffix` expansion) →
   `validate_transform_steps` → resolve named CA/mirror refs and compute the `transform_version`
   content hash → resolve destinations → `detect_alias_collisions` across **all** policies. Any
   unknown ref, unreadable cert, or alias collision surfaces here, before any write.
2. **Apply (per-policy isolated — a failure marks that policy `partial`, others continue).**
   Configure registry TLS / login once per host. For each target: read source state (`inspect`)
   and the recorded mirror state (the `org.opencontainers.image.base.digest` +
   `io.knock.transform.version` annotations), then compute per-variant `to_import` / `to_update` /
   `aliases` and the target `to_delete`. Each output tag goes copy or rebuild, by digest; both paths
   then `annotate` with the provenance stamp, attach the SBOM and, when a signer is configured,
   `attest` the stamped digest, and sign it when it is admitted. **The tag is written last** (ADR
   0073), so a failure leaves it where it was. An already-mirrored tag that predates signing gets its
   attestation back-filled. Aliases are `copy`; deletions are `delete_tag`.

**Change detection is provenance-based.** knock compares the **recorded** `base.digest` against
the current source digest — never mirror-vs-source (a rebuilt image's digest differs by
construction). Two axes:

- recorded `transform.version` ≠ desired ⇒ **update now** (the operator changed the hardening — no
  grace);
- else the source digest moved within the **7-day stability window** of its push time ⇒ **skip**
  (let a half-pushed tag settle); else **update**.

Moving-tag aliases are exempt from the grace window.

**Concurrency & scale-out.** Within a run, tag operations execute in parallel, bounded by
`KNOCK_MAX_CONCURRENCY` (or `--concurrency` / `-j`); set it to `1` for sequential runs. To scale
*across* processes, `domain/sharding.py` (`policy_shard` / `owns`) assigns each policy to a shard by
stable SHA-256 hash, so several pods — a Kubernetes Indexed Job — reconcile disjoint subsets of the
fleet without gaps or double-writes. Every reported operation records the transform steps it applied
and the digest it produced, alongside the source `base.digest` it was built from.

The audit scales the same way: `KNOCK_MAX_CONCURRENCY` (or `--concurrency`) bounds its parallel
reads, and a shard owns *repositories* by the hash of their name. Each shard reports and exits on
its own (ADR 0065).
