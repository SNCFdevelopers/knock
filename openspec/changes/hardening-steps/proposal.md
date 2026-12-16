---
summary: >-
  Add five transform steps that repair what evaluators refuse:
  dropSetuid, setHealthcheck, setLabels, and the behavior-altering
  setUser and removePackages. Staging lets knock check that the rebuilt
  image still starts.
---

# Proposal

## Why

An evaluator such as `regis` refuses images for reasons other than an outdated package. The image runs as root, carries setuid binaries, has no healthcheck or descriptive labels, or ships an unused package with a CVE that has no fix. knock's rebuild path can repair the first case only (`upgradePackages`). Every other refusal waits for upstream, although most of them are a few lines of Dockerfile on top of the source. Staging (ADR 0055) now lets a rebuilt image be judged before it is placed, so knock can safely offer repairs that change what the image does, provided it checks the image still starts.

## What Changes

- Three new transform steps that do not change what the image runs:
  - `dropSetuid {}`: clears the setuid and setgid bits on every regular file of the image's root filesystem.
  - `setHealthcheck { command, interval?, timeout?, retries? }`: declares a `HEALTHCHECK` in exec form. Config only, no `RUN`.
  - `setLabels { labels }`: declares config labels. The five OCI keys knock stamps (`source`, `revision`, `base.name`, `base.digest`, `created`) are refused.
- Two new transform steps that **change** what the image does, which the vocabulary marks as behavior-altering:
  - `setUser { user }`: the rebuilt image runs as `user` (plain name or `uid[:gid]`, root-equivalent values refused) instead of the user its source declared. At most one per list, and it must be the last step.
  - `removePackages { packages }`: purges the named OS packages through apt or apk. The step fails when a named package is not installed, or when removing the list would take any other package with it.
- A run guard for behavior-altering steps:
  - An import whose transform list contains a behavior-altering step must declare a **`probe`**: a command in exec form that must exit 0 inside the rebuilt image, run as the image's final user, on every platform built. Policy validation refuses the import otherwise.
  - knock runs the probe after the build, through a second BuildKit build `FROM` the rebuilt digest that exports nothing. A failed probe fails the operation: no staged entry, no tag, no signature.
  - `reconcile --apply-plan` refuses the whole plan, before applying anything, when it holds a build operation of such an import and runs without `--stage-to`. A rebuilt image whose behavior changed is never pushed straight to its destination: the external evaluator judges it in staging first.
- An example policy under `docs/examples/`, an ADR, and the `make reference` regeneration.

Not in this change: rebasing onto an internal base image (a later direction, which needs `org.opencontainers.image.base.digest` on the source and application layers that do not depend on the base), `squash`, Copacetic, repairs of application dependencies (Go modules, npm, pip), `chown` of application paths for `setUser`, service-level tests (open ports, readiness), attesting the probe's result, and steps chosen automatically from a verdict (the trigger stays human, D-12).

## Capabilities

### New Capabilities
- `transform-hardening-steps`: `dropSetuid`, `setHealthcheck` and `setLabels`, what each renders, and what validation refuses.
- `transform-behavior-altering-steps`: `setUser` and `removePackages`, how each is marked behavior-altering, the precedence of `setUser` over the source user restored by the rebuild path, and the ways `removePackages` fails loudly.
- `rebuild-probe`: the `probe` field, when it is required, how and as whom it runs, what a failure does, and the staging requirement for imports with a behavior-altering step.

### Modified Capabilities
- (none). The rebuild path's restoration of the source user is specified by `rebuild-source-user` in the unarchived change `upgrade-packages-step`. This change does not alter that requirement. It adds, in `transform-behavior-altering-steps`, the one case where `setUser` replaces the user restored by the rebuild path.

## Impact

- `knock/domain/transforms/steps.py` (five compilers), `base.py` (`alters_behavior` class attribute, default `False`), `registry.py` (tuple entries), `render.py` (ordering rules for `setUser`, the probe Dockerfile, final `USER` precedence).
- `knock/domain/mirror_policy.py` (`probe` on `Defaults` and `ImportProfile`, plus validation that ties it to behavior-altering steps).
- `knock/ports/image_builder.py` (a build that exports nothing), `knock/adapters/buildkit_cli.py` (`--output type=cacheonly`), `tests/fakes/image_builder.py`, `tests/fake-bins/buildctl`.
- `knock/use_cases/reconcile_registry.py` (runs the probe after the build, refuses behavior-altering builds without staging), `knock/errors.py` (one new `DomainError` leaf for the missing staging).
- Published contracts: the `MirrorPolicy` JSON Schema and `docs/reference/` (regenerated). The transform predicate `/v1` is unchanged: the new steps appear in `steps[].params`.
- Depends on `stage-and-promote-rebuilds` (ADR 0055) being in place. No new port, adapter or external system, so the C4 model does not change.
