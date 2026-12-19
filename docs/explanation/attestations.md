# Transforms & signed attestations

## Transform vocabulary

Hardening steps are pluggable primitives: `injectCA`, `rewritePackageSources`, `setTimezone`
(e.g. `setTimezone: { zone: Europe/Paris }`), `dropSetuid`, `setHealthcheck`, `setLabels`, and
two that change what the image does, `setUser` and `removePackages` (see the
[hardened runtime example](../reference/examples/hardened-runtime.md)). Adding a primitive is a
single self-contained compiler in `knock/domain/transforms/steps.py`.

## Signed attestations (SLSA / in-toto)

knock can additionally **sign** the lineage of each image it places. Set `KNOCK_ATTEST_SIGNER` to
`keyless`, `kms`, or `key` (default `""` = off, no attestation — exactly like an empty
`KNOCK_LABEL_PREFIX` emits no labels) and ensure `cosign` is on `PATH`. A rebuild then carries two
provenances, a copy one lineage statement:

- **BuildKit's `https://slsa.dev/provenance/v1`**, on a rebuild: how the layers were built. knock
  only enables it (`--opt attest:provenance=mode=max`); BuildKit stores it in the image index,
  unsigned.
- **knock's `https://slsa.dev/provenance/v1`**, on a rebuild, signed by the configured signer and
  attached as an OCI referrer: why the image was built and from which source. Its build type is
  `https://knock.dev/buildtypes/transform/v1`. `externalParameters` holds the policy, import,
  variant, resolved steps and remediation; `internalParameters` the transform version;
  `resolvedDependencies` the source (`oci://<repository>` and its digest, named `source`);
  `runDetails.builder.id` the builder id (`KNOCK_ATTEST_BUILDER_ID`). See the
  [schema](../reference/schemas/transform-provenance.md).
- **SLSA `https://slsa.dev/dependency/v1`**, on a copy, signed the same way. It is SLSA's
  Dependency Ingestion Provenance, a working draft that knock follows: `ingestor` (the builder
  id), `ingestionPlatform` (`https://knock.dev`), `upstream` (`oci://<host>`, repository, tag,
  digest), `ingestion` (time, `oci://<destination>:<tag>`), and knock's `policy`, `import`,
  `variant` under `knock`. A copy is not a build, so it gets no provenance: a verifier that
  requires a SLSA provenance must not take a copy for a rebuild. See the
  [schema](../reference/schemas/dependency-predicate.md).

A verifier that reads SLSA (Kyverno, `slsa-verifier`, regis) reads a rebuild's lineage without a
knock-specific schema. It tells knock's provenance from BuildKit's by the signature and the
build type.

Trust is org configuration, never baked in: `keyless` uses Fulcio + an OIDC identity
and a transparency log; `kms`/`key` sign with `KNOCK_ATTEST_KEY_REF` (a KMS URI or a key path).
With `kms`/`key`, a blank `KNOCK_ATTEST_REKOR_URL` writes **no transparency-log entry** — the
air-gapped path. See [`attested/redis.yml`](../examples/attested/redis.yml).

With `keyless`, knock refuses to start unless `KNOCK_ATTEST_FULCIO_URL` and
`KNOCK_ATTEST_REKOR_URL` are both set. The public Sigstore is a choice you state with
`KNOCK_ATTEST_PUBLIC_SIGSTORE=true`: each signature then publishes the image digest, the signer
identity and the OIDC issuer in a log that anyone can read and nobody can delete.

The **same signer** also covers the **`knock attach` path**: with `KNOCK_ATTEST_SIGNER` set, each
ingested scan result is attached *both* as the raw SARIF referrer *and* as a signed in-toto
attestation (`https://knock.dev/predicate/scan/v1`) over the image digest — so a downstream
admission controller can *require* a signed scan, not merely read an annotation. A copy with no
scan carries its signed `dependency/v1` lineage and its SBOM, no scan attestation.

The **same signer** also covers the **SBOM** on every placed image: with `KNOCK_ATTEST_SIGNER` set,
each attached SBOM is *also* emitted as a signed in-toto attestation over the image digest, with the
canonical predicate type (`https://spdx.dev/Document` / `https://cyclonedx.org/bom`) — so a downstream
gate can `cosign verify-attestation --type spdxjson` and require a trustworthy SBOM, not merely read
the raw referrer. Presence is unconditional; this signed twin is the trust tier. See
[Package-level SBOM](sbom.md#presence-then-trust).

## The report an admission was judged on

Under a gate (`reconcile --apply-plan`, `promote`), the orchestrator hands knock the regis report
each approved image was judged on (`evidence.report`). With `admit: true`, knock signs it on the
placed digest as `https://regis.dev/predicate/report/v1`, last before the image signature. The
predicate is the report as regis wrote it: regis owns its schema.

The report is kept apart from the verdict. It depends on the image, the tool versions and the
vulnerability database, not on the playbook. When a playbook is published, a re-judge reads the
signed report and runs `regis evaluate` on it: no new scan, and the same findings the admission
saw. See the [gate example](../reference/examples/gate.md) and
[ADR 0070](../architecture/decisions/0070-attest-the-admission-report.md).
