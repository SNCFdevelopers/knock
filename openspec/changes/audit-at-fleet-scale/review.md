# Review

Architecture, then security, on `proposal.md`, `design.md` and `specs/`, before the plan. Both were
applied by hand against the code, the ADRs and a local stub registry; no separate reviewer took part.

| # | Grid | Finding | Severity | Outcome |
| --- | --- | --- | --- | --- |
| 1 | Architecture | ADR 0042 calls a periodic full walk non-viable. The spec contradicted it without saying so. | High | Fixed: design Context; a new ADR amends 0042. |
| 2 | Architecture | `regctl` does not retry a 503, so one blip among 150,000 reads turns the night red. | High | Fixed: D6 and a requirement. |
| 3 | Architecture | `--signed` and `--sbom` probe the tag, not the digest read before. A moved tag mixes two images. | Medium | Fixed: D4 and a requirement. |
| 4 | Architecture | `NAME_UNKNOWN` is read as "empty". On a later page it would truncate the catalog again. | High | Fixed: D1. |
| 5 | Architecture | A shard that never runs is invisible: the others stay green. | Medium | Documented: `completions` equals `--shard-count`. |
| 6 | Security | An account that can list nothing gives zero images, so the gate passes. | High | Fixed: a gate fails on an empty registry. A partly filtered catalog stays undetectable: documented. |
| 7 | Security | `--limit` with a gate passes on a sample. | Medium | Fixed: refused. |
| 8 | Security | The stamp and the presence of a signature can be forged by anyone who can push. | High | Accepted by the maintainer (2026-12-14): documented as a limit. Cryptographic checks are a separate change. |
| 9 | Security | The reference deployment runs `gc --apply` weekly, so the upgrade alone can widen deletions. | High | Fixed: kill switch first, in the release notes. |
| 10 | Security | 160 connections, each authenticating, can degrade a registry that serves production. | Medium | Mitigated: raise in steps, before the schedule. |
| 11 | Security | Every shard would hold `reconcile`'s push credentials. | Medium | Documented: read-only account. |

Found by the independent review of the first task (2026-12-14):

| # | Grid | Finding | Severity | Outcome |
| --- | --- | --- | --- | --- |
| 12 | Architecture | Without `--limit`, Harbor ignores `last`: every audit, `purge` and `gc` would fail on Harbor. | Critical | Fixed: D1. |
| 13 | Architecture | `regctl` sorts its default output, so the cursor could be the wrong name and a complete catalog refused. | Critical | Fixed: D1. |
| 14 | Security | An empty page that announces another was read as the end. | Medium | Fixed: D1. |
| 15 | Architecture | When a second registry fails, `purge` and `gc` lose the report of deletions already made in the first. This predates the change. | Medium | Open: separate change. |
| 16 | Security | On Zot, deleting the cursor repository during the walk ends it early without an error. | Low | Documented as a limit: D1. |
| 17 | Architecture | distribution configured with `catalog.maxentries` below 100 refuses the page size, and the command fails. | Low | Documented as a limit: D1. |

Found by the independent review of the second task (2026-12-14):

| # | Grid | Finding | Severity | Outcome |
| --- | --- | --- | --- | --- |
| 18 | Security | A repository the catalog names but the tag listing does not know disappeared without a trace. | High | Counted and shown, not failed: D5. |
| 19 | Security | A shard index out of range, or no configured registry, audited nothing and passed. | High | Fixed: refused in the use case, D5. |
| 20 | Architecture | An image that cannot be read must not cost the rest of the report. | Medium | Fixed: an error on that image. |
| 21 | Architecture | Overlapping registry entries counted images twice. | Medium | Fixed: D2. |
| 22 | Architecture | A tag deleted during the walk fails the audit. | Low | Documented: D6. |
| 23 | Architecture | Failed listings are retried one at a time, which is slow when a registry times out. | Low | Accepted: the audit fails anyway. |

Found by the independent review of the third task (2026-12-14):

| # | Grid | Finding | Severity | Outcome |
| --- | --- | --- | --- | --- |
| 24 | Security | `--shard-count` without `--shard-index` audited shard 0 in every job, and all could pass. | High | Fixed: refused. |
| 25 | Security | An entry whose repositories yield no image passes when another entry has images. | Low | Documented as a limit: D5. |

Found by the final review of the whole change (2026-12-14):

| # | Grid | Finding | Severity | Outcome |
| --- | --- | --- | --- | --- |
| 26 | Architecture | The audit parsed whole manifests when it needs only the annotations. | Medium | Fixed: D4. |
| 27 | Architecture | Telling an unknown repository from a failed listing was too loose. | Medium | Fixed: stricter match on the registry's answer. |
| 28 | Architecture | One failed catalog page lost the whole shard. | High | Fixed: second attempt, D6. |
| 29 | Architecture | The example schedule overlapped the hourly `reconcile`, which deletes tags and stamps after publishing. | Medium | Fixed: how-to. |
| 30 | Architecture | Docker schema 1 images, which cannot hold annotations, were read as errors. | High | Fixed: read as uncovered. |

No issue found in: passwords (passed on stdin), command injection (argument lists, no shell),
exposure of the JSON report on stdout.
