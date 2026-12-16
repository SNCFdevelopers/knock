---
summary: >-
  knock audit reads the whole catalog page by page, reports unreadable
  repositories instead of stopping, and shards and runs in parallel like
  reconcile. Today a truncated or slow audit can pass silently.
---

# Proposal

## Why

`knock audit` must serve as a scheduled, blocking check on a registry of more than 150,000 images.
Today it cannot:

- **It can miss repositories silently.** `regctl repo ls` returns one page of the catalog. Against
  a local stub registry serving pages of 100, it returned 100 repositories out of 250 and exited 0
  (regctl 0.11.5). A truncated audit can pass. Harbor is not affected: without a page size, it
  returns its whole catalog. Tag listing followed every page (250 of 250).
- **One unreadable repository loses the whole report.** An error while listing tags stops the walk.
- **It is slow.** Images are read one at a time, with two to five `regctl` calls each. The roadmap
  extrapolates 46 to 115 hours for 150,000 images.

## What Changes

- knock reads the whole catalog, page by page, and fails when it cannot. **This also applies to
  `purge` and `gc`**, which share the walk.
- `knock audit` gains `--shard-index`, `--shard-count` and `--concurrency`, with the meaning they
  have on `reconcile`.
- A repository whose tags cannot be listed is reported, the audit continues, and the exit code is
  non-zero.
- The JSON report gains optional fields within `knock.io/v1alpha1`: `repository_errors`, its count,
  and `shard`.
- A `--fail-on` gate refuses to pass on nothing or on a sample: it fails when a registry yields no
  repository, and cannot be combined with `--limit`.
- Progress goes to stderr.

> [!WARNING]
> On a registry whose catalog spans several pages, `purge --apply` and `gc --apply` can delete in
> repositories they never saw before. The reference deployment runs `gc --apply` weekly, so the
> upgrade alone is enough. The release notes must open with this: set `KNOCK_DRY_RUN_DELETIONS=true`
> before upgrading, read one dry run of each, then unset it.

## What a green audit proves

It finds images that bypassed knock by mistake. It does not resist someone who can push to the
registry: the stamp is an annotation anyone can write, and `--signed` checks that a signature is
present, not that it is valid (ADR 0026). It also sees only what its account can list.

The audit only reads, so its job should use a read-only account able to list the whole catalog, not
the one `reconcile` pushes with. The how-to must say both, and that the Job's `completions` must
equal `--shard-count`: a missing shard cannot report itself.

## Not in this change

- A merged report across shards: each shard passes or fails alone.
- A resume file: rerunning the failed shard is the resume.
- Replacing `regctl` with an HTTP client: revisit if measurements show it is needed.
- Sharding or parallel reads for `purge` and `gc`, and their handling of unreadable repositories.
- Auditing only the repositories a pull request touches.
- Verifying signatures during the audit.

## Impact

- Code: `RegctlAdapter`, `use_cases/audit.py`, `cli/audit.py`, `domain/sharding.py` (reused).
- Docs: audit how-to, CLI and schema reference, roadmap, and a thin ADR amending 0042.
