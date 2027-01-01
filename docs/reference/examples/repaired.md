# Repair rebuild

A rebuild that happens on order only. The steps sit under `remediate:`, on an import that otherwise copies: once `rewritePackageSources` has pointed the image at the internal mirror, `upgradePackages` upgrades every installed OS package (apt on Debian and Ubuntu, apk on Alpine). It is how a version flagged with a fixable CVE gets repaired without waiting for upstream to republish the tag.

[`docs/examples/repaired/redis.yml`](../../examples/repaired/redis.yml)

Run it: needs `buildctl` on `PATH`, a BuildKit daemon, `KNOCK_TRANSFORM_PACKAGE_MIRRORS` set, and a staging registry named in `KNOCK_REGISTRIES`. A plain `knock reconcile docs/examples/repaired` copies the images and repairs nothing.

```bash
knock reconcile docs/examples/repaired --plan-out plan.json
# evaluate each {source}@{sourceDigest}; on an entry to repair, add "remediate": {"epoch": "2027-01-01"}
knock reconcile docs/examples/repaired --apply-plan plan.json --stage-to staging --staged-out staged.json
# evaluate each {staged}@{stagedDigest}, remove the refused entries
knock promote docs/examples/repaired --staged staged.json
```

What to know before you use it:

- **The order is the trigger.** Nothing is repaired until an approved plan carries `remediate: {epoch}` on an operation, and only that operation is. The policy takes no `epoch`: it comes with the order.
- **The sequence of steps is enforced.** `upgradePackages` without `rewritePackageSources` before it, in the transform or in the same list, is a validation error (exit 1, nothing placed), so an upgrade never reaches a public repository.
- **It fails rather than pretend.** An image with neither `apt-get` nor `apk` (rpm-based, distroless) fails the build for that tag, each time a repair is ordered. The signed lineage never claims an upgrade that did not happen.
- **An unreachable mirror fails the rebuild.** If a package repository cannot be fetched, the build fails for that tag and nothing is pushed, even when only one repository of several is missing. `rewritePackageSources` points every repository the image declares at your mirror, so an image that adds a vendor repository needs the mirror to serve it under its original path.
- **A root source can be repaired to a non-root user.** End `remediate:` with `setUser` ([`alpine.yml`](../../examples/repaired/alpine.yml)), and declare a `probe`. The step applies to a source that runs as root only; a source that declares another user keeps it, and the stamp (`io.knock.remediation.skipped`) and the signed predicate (`remediation.skipped`) say so.
- **The source's user is kept.** A source image that declares a non-root `User` is rebuilt as root and restored to that user. A `User` value that is not a plain `name` or `uid[:gid]` fails the operation (`UnsafeSourceUserError`).
- **Only OS packages are repaired.** The application binary, statically linked helpers and bundled language modules are not touched: on `redis:7.2.0`, every fixable finding on Debian packages goes away, while those on the `redis` binary and on the Go modules of the bundled `gosu` remain. Only a newer upstream image removes them.
- **knock does not judge the result.** It holds the repaired image in a staging registry, for you to evaluate before `knock promote` places it ([gate example](gate.md)). Without `--stage-to`, the ordered operation is withheld. `apt-get upgrade` does not install new dependencies, so a fix that needs one stays unapplied and your scanner will still report it.

Decision record: [ADR 0054 — `upgradePackages`, the repair step](../../architecture/decisions/0054-upgrade-packages-step.md).
