# Tasks

## 1. Foundations

- [x] 1.1 Confirm `upgrade-packages-step` and `stage-and-promote-rebuilds` are merged on `main` (`--stage-to`, `knock promote`, `rebuild-source-user`); stop and finish them first if not
- [x] 1.2 Write the regression guard before any change: freeze the Dockerfile text and `transform_version` of `docs/examples/hardened/redis.yml` and `docs/examples/repaired/redis.yml`, with an empty source user and with `app`, in `tests/unit/domain/transforms/test_render.py` / `test_version.py`; verify green on `main`

## 2. Domain: vocabulary property and non-altering steps

- [x] 2.1 `knock/domain/transforms/base.py`: `alters_behavior: ClassVar[bool] = False` on `TransformStepCompiler`; verify `test_registry.py` asserts the four existing steps are not behavior-altering
- [x] 2.2 `steps.py` `DropSetuid` (no params, `extra="forbid"`, fragment `RUN find / -xdev -type f -perm /6000 -exec chmod ug-s {} +`); verify `test_steps.py` asserts the exact text and `test_validate.py` refuses any parameter
- [x] 2.3 `steps.py` `SetHealthcheck` (`command` non-empty list without newlines, `interval`/`timeout` matching `^[0-9]+(ms|s|m|h)$`, `retries` ≥ 1); fragment `HEALTHCHECK [opts] CMD <json>`; verify `test_steps.py` for minimal and full params and `test_validate.py` for newline, bad duration and `retries: 0`
- [x] 2.4 `steps.py` `SetLabels` (`labels` non-empty, keys matching `^[a-z0-9]+([._-][a-z0-9]+)*$`, the five stamped OCI keys refused); fragment one `LABEL` with sorted JSON-encoded pairs; verify `test_steps.py` for ordering/quoting, `test_validate.py` for each stamped key, and `test_version.py` that map order does not change the version
- [x] 2.5 `registry.py`: add the three compilers; verify `test_registry.py` lists seven names

## 3. Domain: behavior-altering steps

- [x] 3.1 `steps.py` `SetUser` (`alters_behavior = True`, `user` matching `_SAFE_USER`, root-equivalent refused); fragment `USER <user>`; verify `test_steps.py` and `test_validate.py` (`0`, `root`, `a b`, `x\nRUN y` refused)
- [x] 3.2 `render.py` `validate_transform_steps`: at most one `setUser`, and it must be last; verify `test_validate.py` (two `setUser` refused, `setUser` before `dropSetuid` refused, last accepted)
- [x] 3.3 `render.py` `render`: with a trailing `setUser`, emit `USER root` only for a non-root source and skip the source-user restore; verify `test_render.py` for root source + `setUser`, `app` source + `setUser` (no `USER app`), and task 1.2's frozen texts unchanged
- [x] 3.4 `steps.py` `RemovePackages` (`alters_behavior = True`, names matching `^[a-z0-9][a-z0-9+._-]{0,127}$`): one `RUN set -eu` with the apt branch (`dpkg-query` check, `apt-get -s purge` extra-package check, `apt-get -y purge`), the apk branch (`apk info -e`, `apk del -s` check, `apk del`), and the named failure otherwise; verify `test_steps.py` asserts the exact text and `test_validate.py` refuses `;`, spaces, uppercase and 129 characters
- [x] 3.5 `registry.py`: add both compilers; verify `test_registry.py` lists nine names and marks exactly `setUser` and `removePackages` behavior-altering

## 4. Policy: the probe field

- [x] 4.1 `mirror_policy.py`: `Probe` model (`command` non-empty list, no newline, `extra="forbid"`) and `probe: Probe | None` on `Defaults` and `ImportProfile` with `Field(description=…)`; verify `tests/unit/domain/test_mirror_policy.py` parses and refuses a newline
- [x] 4.2 `mirror_policy.py` `model_validator`: for every import and variant whose effective transform holds a behavior-altering step, require an effective `probe` (import overrides defaults), with an error naming the import and step; verify `test_mirror_policy.py` for missing probe, inherited probe, variant-level `setUser` and a non-altering list without probe
- [x] 4.3 Extend the `TransformStep.name` description with the five new steps; run `make reference` and verify `git diff --stat docs/reference` shows only the expected schema additions

## 5. Builder: a build that exports nothing

- [x] 5.1 `knock/ports/image_builder.py`: `BuildRequest.push: bool = True`; `tests/fakes/image_builder.py` journals `push` and can fail probe builds only (`fail_probe=True`); verify the fake's own tests
- [x] 5.2 `knock/adapters/buildkit_cli.py`: no `--output` when `push=False`; verify `tests/integration/test_buildkit_cli.py` with a `tests/fake-bins/buildctl` assertion that the argv holds no `--output` and keeps `--opt=platform=…`

## 6. Use case

- [x] 6.1 `knock/errors.py`: `ProbeFailedError(DomainError)` and `UnstagedBehaviorChangeError(DomainError)`; verify `tests/unit/test_errors.py` maps both to exit 1
- [x] 6.2 Pure function in `knock/domain/` returning the (import, step) pairs of a plan's build operations that carry a behavior-altering step; verify a unit test with a mixed plan
- [x] 6.3 Apply entry (`reconcile --apply-plan`): without a staging registry and with a non-empty result from 6.2, raise `UnstagedBehaviorChangeError` before any operation; verify in `tests/unit/use_cases/test_reconcile.py` that the fake registry and builder journal nothing and the copy in the same plan is not applied
- [x] 6.4 `reconcile_registry.py`: after the push and digest resolution, when the import has an effective `probe`, render `FROM <repo>@<digest>` + `RUN <json>` and build it with `push=False` on the same platforms; on `BuildkitError` raise `ProbeFailedError` (import, variant, digest) so the operation fails before stamping, SBOM, attestation, staged entry and signature; verify in `test_reconcile.py`: passing probe → staged entry written; failing probe → no annotate/attest/sign journaled, no staged entry, other operations applied, non-zero exit
- [x] 6.5 Run `make lint` and `make test`; verify both green (coverage ≥ 90 %)

## 7. Example, ADR and docs

- [x] 7.1 `docs/examples/hardened-runtime/` (or extend `repaired/`): a public image with `dropSetuid`, `setHealthcheck`, `setLabels`, `setUser` and a `probe`, plus a README walkthrough that runs it with `--stage-to`; no organisation-specific reference; verify `tests/unit/use_cases/test_examples_schema.py` accepts it and the index `README.md` lists it at the right place
- [x] 7.2 ADR `docs/architecture/decisions/0058-hardening-steps.md` (behavior-altering property, probe as a run guard and its limits, staging requirement, runbooks: probe failing every pass, `UnstagedBehaviorChangeError`, a `removePackages` that drags dependents), linking this change's proposal and design; note that the C4 model is unchanged; verify the file exists and its links resolve, and `docs/architecture/workspace.dsl` is untouched

## 8. Local verification

- [ ] 8.1 Real run from the runtime image built on this branch, against a throwaway source registry, a throwaway staging registry and `moby/buildkit:v0.30.0-rootless`: `nginx:1.25` and `redis:7.2` with `dropSetuid` + `setUser` + a probe, and `removePackages` on a Debian and an Alpine image; then `regis analyze` on each staged digest. Verify: setuid bits gone, `no-root` passes, probe failure on a deliberately broken probe leaves no staged entry, a dragging `removePackages` fails with its named message; record results and the answers to design.md's two open questions in the ADR
- [x] 8.2 Run `knock reconcile --plan-out` on the unchanged existing local policies and verify the plan is `keep` everywhere (no spurious rebuild from the renderer change). Done 2026-11-08 with `docs/examples/reference/` `busybox` (copies, aliases) and `debian-tz` (rebuilds with `setTimezone`), on a throwaway `registry:2` and `moby/buildkit:v0.30.0`: placed with knock 0.17.0 (`main`, 7b05fc6), then planned with this branch (970674d): `skipped=4`, no operation, and the plan is byte-identical to the one 0.17.0 writes on the same registry. `debian-xz` was left out: its source is the fixture `make seed-incident` builds in the kind stack, and it uses the same `setTimezone` step as `debian-tz`.
