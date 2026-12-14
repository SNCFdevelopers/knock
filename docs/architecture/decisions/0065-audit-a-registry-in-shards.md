# 65. Audit a whole registry, in shards

Date: 2026-12-14

## Status

Proposed

Amends [42. The platform-internal scan/SBOM pipeline is incremental](0042-platform-scan-pipeline-incremental-reconcile-fed.md)
and [14. Coverage audit](0014-coverage-audit.md).

## Context

ADR 0042 judged a periodic walk of 150,000 images non-viable: 46 to 115 hours at about one second
per image, unless a persistent registry client replaced `regctl`. It did not weigh parallel reads.
The audit is now needed as a scheduled, blocking check on a registry of that size. On a registry
that pages its catalog by default, it also read only the first page, without saying so. Harbor
returns the whole catalog and was not affected.

## Decision

- **The audit walks the whole registry, in shards.** A shard owns repositories by a hash of their
  name, as `reconcile` does for policies, and reads them in parallel.
- **When knock cannot establish that it read the whole catalog, the command fails.** This holds for
  `audit`, `purge` and `gc`.
- **Each shard passes or fails alone.** There is no merged report and no resume file: rerunning the
  failed shard is the resume.
- **A gate does not pass on nothing or on a sample.** It fails when a registry lists no repository,
  and refuses `--limit`.
- **`regctl` stays the registry client.** The scan pipeline stays incremental, as ADR 0042 ruled.

## Consequences

- On a registry that pages its catalog by default, `purge --apply` and `gc --apply` can delete in
  repositories they never saw before.
- A green audit finds images that bypassed knock by mistake. It does not resist someone who can push
  to the registry, and sees only what its account can list.
- The audit reads tags only: an image pushed by digest, without a tag, does not appear in the report.
- A shard that never runs cannot report itself: the Job's `completions` must equal `--shard-count`.
- A shard cannot judge repositories that yield no image. Someone must compare the counts of all the
  shards.
- A tag deleted during the walk fails the audit.
- Two registry limits remain. Zot can end the catalog early, without an error, if a repository is
  deleted during the walk. A registry that refuses pages of 100 names makes the command fail.

Full design: `openspec/changes/audit-at-fleet-scale/design.md` (under `openspec/changes/archive/`
once the change is complete).
