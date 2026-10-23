# Hardened runtime

The [hardened rebuild](hardened.md) taken one step further. Three steps harden the image without changing what it runs: `dropSetuid` clears the setuid and setgid bits on every file, `setHealthcheck` declares an exec-form `HEALTHCHECK`, and `setLabels` declares descriptive config labels. One step changes what it does: `setUser` makes the rebuilt image run as the user the policy names. That step is **behavior-altering**, so the import declares a **probe**, a command that must exit 0 inside the rebuilt image as its final user, and its rebuilds only reach a destination through the [gate](gate.md) with a staging registry. `removePackages`, the other behavior-altering step, follows the same rules.

[`docs/examples/hardened-runtime/redis.yml`](../../examples/hardened-runtime/redis.yml)

Run it: needs `buildctl` on `PATH`, a BuildKit daemon, and a staging registry named in `KNOCK_REGISTRIES`.

```bash
knock reconcile docs/examples/hardened-runtime --plan-out plan.json
# evaluate each {source}@{sourceDigest}, remove the refused entries
knock reconcile docs/examples/hardened-runtime --apply-plan plan.json --stage-to staging --staged-out staged.json
# evaluate each {staged}@{stagedDigest}, remove the refused entries
knock promote docs/examples/hardened-runtime --staged staged.json
```

What to know before you use it:

- **Two kinds of step.** `dropSetuid`, `setHealthcheck` and `setLabels` are not behavior-altering: an import that lists only them, with or without `injectCA` / `rewritePackageSources` / `setTimezone`, needs neither a probe nor staging and is placed as any rebuild is. `setUser` and `removePackages` are. The property belongs to the step, never to the policy.
- **The probe is a run guard, not a test.** It proves that one command runs, as the final user, on every platform the rebuild built. It runs as a second BuildKit build `FROM` the pushed digest that exports nothing, so it adds no tag, layer or referrer anywhere. Pick a command that touches what the service needs (its binary, its writable paths); `--version` proves little. Anything deeper is the evaluator's job, in staging.
- **A failed probe fails the operation.** No stamp, no SBOM, no attestation, no entry in the staged file, no signature; the other operations of the run continue and the command exits non-zero. The pushed image stays in staging, unnamed; knock never deletes from staging. The next pass plans the same rebuild again.
- **`--apply-plan` without `--stage-to` refuses the whole plan** when it holds a rebuild of an import with a behavior-altering step (exit 1, before anything is applied, naming each import and step). A rebuilt image whose behavior changed is never pushed straight to its destination.
- **`setUser` is the last step, once.** Every other transform instruction still runs as root; the rebuilt image's config declares the user, and the source's user is not restored. Root-equivalent values (`root`, `0`, `0:0`) are refused. knock does not `chown` anything: a service that starts but then cannot write its data directory is caught by the evaluator in staging, not by the probe, unless the probe writes there (`["sh", "-c", "touch /data/.probe"]`).
- **`removePackages` removes exactly what it names.** Through apt (Debian, Ubuntu) or apk (Alpine), with no repository needed. The build fails, naming the step and the packages, when a name is not installed, when the removal would also take a package that is not named (found by a simulated removal first), when a package manager would keep a named package something still requires, or when the image has neither `apt-get` nor `apk`. On apt, orphaned dependencies stay; on apk they go with the package, so name them too (`curl` on Alpine takes nine libraries with it, and the failure lists them). Example: `- removePackages: { packages: [curl, wget] }`.
- **Changing the probe alone rebuilds nothing.** The probe is not part of the transform version. It first runs at the next rebuild; to re-probe now, change any step parameter, or bump `upgradePackages`' epoch through a remediation order.
- **Validation refuses what it can.** A `setUser` that is not last, a second `setUser`, a stamped OCI key under `setLabels`, a parameter on `dropSetuid`, a malformed duration or a newline in a command fail at validation (exit 1, nothing planned). An import with a behavior-altering step and no effective `probe` (its own, or the defaults') is refused the same way.

Decision record: [ADR 0059 — hardening steps, and a probe for the ones that change behavior](../../architecture/decisions/0059-hardening-steps.md).
