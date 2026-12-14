# Tasks

> Steps, tests and code are in the local plan (`docs/superpowers/plans/`, not committed).

## 1. Adapter

- [x] 1.1 Page the catalog, and fail on a repeated page or a late error
- [x] 1.2 Read digest and annotations in one call, and refuse a missing digest

## 2. Use case

- [x] 2.1 Audit only the repositories the shard owns, with parallel reads in a stable order
- [x] 2.2 Report unlistable repositories, and attempt each failed read twice, the catalog included
- [x] 2.3 Probe signatures and SBOMs on the digest; refuse an empty registry under a gate

## 3. Command line

- [x] 3.1 Add `--concurrency`, `--shard-index`, `--shard-count`; refuse `--limit` with a gate
- [x] 3.2 Send progress to stderr; regenerate the CLI and schema reference

## 4. Docs

- [x] 4.1 Write ADR 0065, amending 0042 and 0014
- [x] 4.2 Extend the audit how-to: Indexed Job, read-only account, what a green audit proves
- [x] 4.3 Update arc42 sections 6 and 8, and the roadmap

## 5. Verification

- [x] 5.1 Lint, tests and branch coverage pass
- [ ] 5.2 Audit a paged stub registry with `regctl` 0.11.6
- [ ] 5.3 Open the release notes with the `purge` and `gc` warning
- [ ] 5.4 Measure with `--limit` on the real registry, then choose the number of shards
