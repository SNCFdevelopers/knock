# Design

## Context

`audit`, `purge` and `gc` share `walk_repo_refs`, which calls `RegistryPort.list_repositories`.
`reconcile` already has stable sharding (`domain/sharding.owns`) and a pool sized by
`KNOCK_MAX_CONCURRENCY` (default 4).

ADR 0042 judged a periodic full walk non-viable at one second per image, and tied it to a
persistent registry client. It ruled on the scan pipeline, which stays incremental. This change
reopens the walk for the audit alone, because 0042 did not weigh parallel reads. A new ADR amends it.

## Decisions

### D1. Page the catalog in the adapter

`list_repositories` repeats `regctl repo ls --limit=100 --last=<last name>` until a page is empty. A
short page proves nothing: registries cap pages differently. `--limit` is required: Harbor ignores
`last` without it. Names are printed by a template, in the registry's order, because `regctl` sorts
its default output and the cursor would then be wrong.

A non-empty page without any new name, an empty page that announces a next one (`Link` header), or any error
after the first page (`NAME_UNKNOWN` included) raises `RegctlError`: better a false failure than a
false pass.

Two limits remain. On Zot, if the repository used as the cursor is deleted between two pages, the
registry answers an empty page and the walk ends early without an error. A registry that refuses page
sizes of 100 (distribution with `catalog.maxentries` below 100) makes the command fail.

### D2. Shard by repository name

`owns("<host>/<repository>", ...)` hashes the name, so assignment survives a catalog that changes
between two shards' reads. A repository covered by two configured entries is read once. One repository with many tags can unbalance the shards.

### D3. Two parallel stages

One pool lists the tags of the owned repositories, then reads the images. Results keep the walk
order. With `--limit`, tags are listed lazily, in sequence, and the limit applies per shard.
Registry sessions open before the pool starts, because `regctl` then writes its configuration file;
shards run in separate pods for the same reason.

### D4. One call per image, probes on its digest

`get_annotations` reads digest and annotations from one `regctl manifest get`, and refuses a malformed
digest. `regctl` extracts the annotations, so the rest of the manifest is never parsed. The `--signed` and `--sbom` probes then target that digest, as `verify` does, so one outcome
never mixes two images when a tag moves.

### D5. Repository errors sit beside image outcomes

`outcomes[].image_ref` is documented as a tagged image, so a repository there would change its
meaning. `repository_errors[]` and `counts.repositories_errored` are new; `shard` is null when
unsharded.

A repository that the catalog names but the tag listing does not know is counted, not failed:
distribution answers `NAME_UNKNOWN` for a repository that holds only untagged manifests. The cost is
that a repository hidden from the account passes; `repositories_without_images` makes it visible.

The use case itself refuses a shard index out of range, and a gate with a limit, without any registry,
or, when unsharded, without any image. A shard cannot tell whether owning only such repositories is
normal: compare `repositories_without_images` with `repositories` over all the shards. The same
comparison is needed when one configured entry has images and another has none.

### D6. One second pass over failures

On a stub registry, `regctl` 0.11.5 retried a 429 (five attempts in three seconds) but not a 503.
Over 150,000 images, isolated failures would make every night red. Each failed read gets a
second attempt: a listing when its result is collected, an image after all the others, a catalog at once and from its first page. The retry lives in the audit,
not in the adapter, so `purge` and `gc` keep failing on the first error.

A tag deleted during the walk fails twice and fails the audit. Run the audit away from `purge` and
retention jobs.

## Risks

- **Registry load.** Each call opens its own connection and authenticates. 20 shards of 8 readers
  are 160 at once, on a registry that also serves production. Measure with `--limit` and raise the
  concurrency in steps before enabling the schedule. The ideal figure is 17 to 43 minutes.
- **regctl version.** Checks used 0.11.5; the image ships 0.11.6. Repeat them.

## Testing

Adapter: several pages, empty catalog, repeated page, late error. Use case: unreadable repository,
recovery on the second pass, shards owning each repository exactly once, same report at concurrency
1 and 8, and each refused gate.
