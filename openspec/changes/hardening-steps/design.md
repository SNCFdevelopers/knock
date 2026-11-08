# Design

## Context

A rebuild renders `FROM <source@digest>` plus each step's fragment, in policy order. Before the first fragment it switches to `USER root` when the source declares a non-root user, and it restores that user after the last fragment (`render.py`, ADR 0054). `validate_transform_steps` is the single entry for vocabulary, parameter and ordering rules. `Registry` stays a name-to-compiler map. `_build_variant` renders the Dockerfile, writes the context and calls `ImageBuilderPort.build_and_push`. After the push, the use case resolves the digest for stamping, the SBOM and attestation. With `--stage-to`, it pushes to staging and lists the image in the `StagedRebuilds` file (ADR 0055). A variant can override the import's transform list, so the "effective transform" is resolved per variant.

See proposal.md for the motivation and the specs for the requirements.

## Goals / Non-Goals

**Goals:**
- Fit every new step into the existing compiler shape (params model + pure `fragment`), with no new port, adapter or external system.
- Make "behavior-altering" a property of the step, readable by validation and the use case, never repeated in policy YAML.
- Run the probe with the builder knock already drives (BuildKit), without a container runtime.

**Non-Goals:**
- A runtime test of the service (ports, readiness, entrypoint with its default arguments). The probe proves that a command runs as the final user. The external evaluator that judges the staged digest owns anything deeper.
- Signing or attesting the probe's result.

## Decisions

### `alters_behavior` is a class attribute of the compiler

`TransformStepCompiler` gains `alters_behavior: ClassVar[bool] = False`. `SetUser` and `RemovePackages` set it to `True`. Validation and the use case ask the registry (`DEFAULT_REGISTRY.get(name).alters_behavior`). *Alternative:* a policy-side flag per step. Rejected: the risk belongs to the step, and a policy could forget the flag.

### Ordering rules stay in `validate_transform_steps`

Three new checks join the `upgradePackages` rule: at most one `setUser`, `setUser` last, and no root-equivalent `user` (the last one could be a params-model validator, kept next to `_ROOT_EQUIVALENT` for one source of truth). Probe presence is a policy-level rule (it needs defaults/import inheritance and per-variant resolution), so it is a `model_validator` on `MirrorPolicy`, next to `_non_rebuildable_has_no_transform`.

### `render` lets `setUser` replace the restore

When the last step is `setUser`, `render` still emits `USER root` after `FROM` (if the source is non-root, unchanged), skips the trailing `USER <source>`, and the `SetUser` fragment emits `USER <user>`. A root source with `setUser` renders no `USER root`: steps already run as root. Lists without `setUser` render byte-for-byte as today, so no transform version changes.

### Fragments

- `dropSetuid`: `RUN find / -xdev -type f -perm /6000 -exec chmod ug-s {} +`. `-xdev` keeps it off BuildKit's mounts.
- `setHealthcheck`: `HEALTHCHECK [--interval=…] [--timeout=…] [--retries=…] CMD <json array>`. The exec form is the JSON encoding of `command` (`json.dumps`), so quoting is never hand-built. Durations match `^[0-9]+(ms|s|m|h)$`.
- `setLabels`: one `LABEL` with each key and value JSON-encoded (`LABEL "k"="v" …`). Keys are sorted so that the same map yields the same transform version. Keys match `^[a-z0-9]+([._-][a-z0-9]+)*$`, a conservative subset of the OCI annotation key grammar.
- `setUser`: `USER <user>`, validated by the same `_SAFE_USER` pattern as the source user.
- `removePackages`: one `RUN set -eu` that branches on `apt-get` / `apk` like `upgradePackages`:
  - apt: check each name with `dpkg-query -W -f='${Status}'` (must be `install ok installed`), then `apt-get -s purge <names>`, parse the `Purg`/`Remv` lines, fail if any package outside the list appears, then `apt-get -y purge <names>`. No `autoremove`: orphaned dependencies stay. Removing fewer packages than asked is acceptable, removing more is not.
  - apk: check with `apk info -e <name>`, then `apk del --simulate` (alias `-s`) and fail when it lists a package outside the list, then `apk del <names>`.
  - Package names match `^[a-z0-9][a-z0-9+._-]{0,127}$` because they are interpolated into a shell command.

*Alternative for `removePackages`:* allow reverse-dependency removal with an explicit `cascade: true`. Rejected for now: one more knob, and the probe would be the only guard on an unbounded removal.

### The probe is a second BuildKit build that exports nothing

After `build_and_push` and digest resolution, the use case renders a probe Dockerfile:

```
FROM <pushed-repo>@<digest>
RUN ["<cmd>", "<arg>", …]
```

The probe image inherits the rebuilt image's config, so `RUN` runs as the final user with no extra `USER`. It builds for the same platforms. `BuildRequest` gains `push: bool = True`. With `push=False`, the BuildKit adapter passes no `--output`, so buildctl builds and discards. *Alternatives:*
- (a) A stage inside the same Dockerfile. BuildKit prunes unreferenced stages, and referencing one adds a layer to the image.
- (b) Running the image with a container runtime. That would be a new dependency and a new adapter, and the deployed knock has none.
- (c) A trailing `RUN probe` in the image. It mutates the image and its history.

Layer cache: an identical probe against the same digest is a cache hit. That is correct, since the result for that digest and that command is already known.

A non-zero probe exits buildctl non-zero, and the adapter raises `BuildkitError`. The use case catches it around the probe call only, re-raises it as `ProbeFailedError(DomainError)` carrying the import, variant and digest, and reports the operation as failed with reason `probe`. The image already pushed stays in staging, untagged in the destination, unlisted and unsigned. ADR 0055 already accepts that knock never deletes from staging.

### The staging requirement is checked once, before applying the plan

The apply entry computes, from the plan's build operations and the registry, whether any of them carries a behavior-altering step. Without a staging registry it raises `UnstagedBehaviorChangeError(DomainError)`, which names each import and step, before the first operation. The check is a pure function in `domain/` (plan + registry → offending pairs), tested without fakes.

### Probe and transform version

The probe is not part of `transform_version`. It does not change the image. Changing the probe alone therefore plans no rebuild, so the new probe first runs at the next rebuild. To re-probe now, bump `upgradePackages.epoch`, or change any step parameter.

## Risks / Trade-offs

- [`setUser` breaks file ownership or privileged ports] → the probe catches commands that cannot start. A service that starts but then fails on a write is left to the external evaluator in staging. Document picking a probe that touches the writable paths (for example `redis-server --test-memory 1` is not one; `sh -c 'touch /data/.probe'` is).
- [The probe proves little when it is `--version`] → spec names the probe a run guard, not a test. The staging requirement keeps the external evaluator in the loop for every behavior-altering rebuild.
- [Simulated removal output is parsed text] → parse the stable `Remv`/`Purg` prefixes of `apt-get -s` and `apk del -s`'s package lines. Integration test on Debian 12, Ubuntu 24.04 and Alpine 3.20 during implementation, as ADR 0054 did.
- [Multi-platform probes run under emulation] → same cost and limits as the transform `RUN`s on those platforms. Nothing new.
- [A pushed-but-failed image lingers in staging] → accepted by ADR 0055; an ephemeral staging registry clears it.

## Migration Plan

The change is additive. Existing policies validate unchanged, render byte-for-byte, and keep their transform versions. A knock older than this change refuses a policy that names a new step or `probe` (`unknown transform step` / extra field, exit 3 or 1, nothing placed): remove them before downgrading. Removing a step from a policy changes the transform version and rebuilds the selected tags without it in one wave, as for `upgradePackages`.

## Open Questions

- Whether `apk del --simulate` reports reverse-dependency removals on all supported Alpine releases, or whether `apk info -r` (reverse deps) is the more robust check. Settle it during implementation. Either keeps the spec.
- Whether `buildctl` without `--output` still resolves and runs every platform in a multi-platform probe on the deployed BuildKit version. Verify at implementation. The fallback is `--output type=cacheonly`.
