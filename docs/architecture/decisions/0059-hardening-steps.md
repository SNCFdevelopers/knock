# 59. Hardening steps, and a probe for the ones that change behavior

Date: 2026-10-23

## Status

Accepted.

Builds on [54. `upgradePackages`, the repair step](0054-upgrade-packages-step.md) (the rebuild
path runs its steps as root and restores the source user) and
[55. Stage rebuilt images, promote them after a verdict](0055-stage-and-promote-rebuilds.md)
(a rebuilt image can be judged before it is placed). Keeps the trigger human, as
[51. The gate between reconcile's plan and its application](0051-gate-between-plan-and-apply.md)
does: knock learns what to change, never who decided.

Full change: [openspec/changes/hardening-steps](../../../openspec/changes/hardening-steps/proposal.md)
([design](../../../openspec/changes/hardening-steps/design.md)).

## Context

An evaluator refuses images for reasons other than an outdated package: the image runs as root,
carries setuid binaries, declares no healthcheck or descriptive labels, or ships an unused package
with a CVE that has no fix. The rebuild path could repair the first case only (`upgradePackages`).
Every other refusal waited for upstream, although most are a few lines of Dockerfile on top of
the source. Staging (ADR 55) lets a rebuilt image be judged before it is placed, so knock can
offer repairs that change what the image does, provided it checks that the image still starts.

## Decision

- **Five transform steps.** `dropSetuid` clears the setuid and setgid bits on every regular file
  of the root filesystem (`find / -xdev -type f -perm /6000 -exec chmod ug-s {} +`).
  `setHealthcheck` declares an exec-form `HEALTHCHECK` (config only). `setLabels` declares config
  labels, except the five OCI keys knock stamps. `setUser` makes the rebuilt image run as a named,
  non-root user: at most one per list, last, and its `USER` line replaces the restore of the source
  user. `removePackages` purges exactly the named OS packages through apt or apk.
- **Behavior-altering is a property of the step**, never a policy knob: `alters_behavior` on the
  compiler, `True` for `setUser` and `removePackages` only. Validation and the use case read it
  from the registry.
- **A probe guards every rebuild that declares one, and is required by an altering one.**
  `probe: {command}` on the defaults or the import, inherited like the other scalars. Policy
  validation refuses an import whose effective transform (any variant) lists a behavior-altering
  step without an effective probe. After the rebuild pushes, knock resolves the pushed digest and
  runs the probe as a second BuildKit build, `FROM <repo>@<digest>` plus one exec-form `RUN`,
  on the same platforms, with no `--output`: it exports nothing, and the command runs as the
  rebuilt image's final user because the probe image inherits its config. A non-zero probe
  fails the operation (`ProbeFailedError`, exit 1) before the image is stamped, attested, listed
  in the staged file or signed; the other operations continue and the run exits non-zero.
- **Behavior-altering rebuilds only reach a destination through staging.** With `--stage-to`,
  such a rebuild is held like a remediated one (`gate.stages`). Without it,
  `reconcile --apply-plan` refuses the whole plan before applying anything
  (`UnstagedBehaviorChangeError`, exit 1), naming each import and step, from a pure function
  over the plan's operations and the expanded imports.
- **The probe is not part of the transform version.** Changing it alone plans no rebuild; it first
  runs at the next one.

No new port, adapter or external system: the C4 model is unchanged. `BuildRequest` gains `push`
(false ⇒ no `--output`).

## Consequences

- A rebuilt image whose behavior changed is never pushed straight to its destination. An ungated
  `knock reconcile` is not refused: the requirement is scoped to the gated flow, the only one with
  a staging registry; an operator running an altering import ungated places it directly, probed
  but unjudged.
- The probe proves that one command runs as the final user. It is a run guard, not a test: a
  service that starts but fails on its first write is the evaluator's to catch in staging, unless
  the probe writes there. `--version` proves little; the documentation says so.
- The stamp re-digests the manifest after the probe (annotations only): the staged digest differs
  from the probed one by its annotations, with the same layers and the same config.
- A pushed image whose probe failed lingers in staging, unnamed. ADR 55 already accepts that
  knock never deletes from staging; an ephemeral staging registry clears it.
- `setUser` does not `chown` anything; file ownership and privileged ports are the policy
  author's problem, and the probe's or the evaluator's to catch.
- **Verified** with Debian 12 (`debian:12-slim`), Alpine 3.20 and `busybox:1.36`, by running the
  rendered `removePackages` instruction in each:
  - apt: a clean removal purges exactly the names and leaves orphaned dependencies; a removal
    that drags a dependent (`libcurl4` with `curl` installed) fails naming it, from the
    `Purg`/`Remv` lines of `apt-get -s purge`; a name that is not installed fails.
  - apk behaves differently on both sides, which settles the design's open question:
    `apk del` **purges orphaned dependencies with the package** (`curl` takes nine libraries),
    and **silently keeps, exit 0, a package something still requires** (`libssl3`, or
    `ssl_client`, protected through busybox). `apk del -s` is the oracle for both: a `Purging`
    line outside the named list fails the build naming it, and a named package with no
    `Purging` line fails the build naming what requires it (`apk info -r`). So on Alpine a
    policy names the orphans it wants gone along with the package.
  - an image with neither `apt-get` nor `apk` fails naming the step.
- Not verified here: the multi-platform probe under a real BuildKit (`buildctl` without
  `--output` solving every platform), and the end-to-end run of `docs/examples/hardened-runtime`
  against a staging registry; the fallback named by the design is `--output type=cacheonly`.

## Runbooks

- **A probe fails on every pass.** The operation fails, nothing is staged, and the next pass plans
  the same rebuild. Read the operation's error (`ProbeFailedError`, the failing digest in the
  message), run the probe by hand against that digest in staging, then fix the probe or the
  transform. Changing the probe alone does not rebuild: change a step parameter to re-probe.
- **`UnstagedBehaviorChangeError` on `--apply-plan`.** The plan holds a rebuild of an import
  that lists `setUser` or `removePackages`. Add `--stage-to NAME --staged-out FILE` and promote
  after the verdict, or remove the step from the import.
- **`removePackages` drags dependents.** The build fails naming them. On apt, a named package
  is required by another: remove the dependent too, or not at all. On apk, the named package's
  orphaned dependencies would go with it: name them too, or keep the package.
