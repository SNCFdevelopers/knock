# Transforms & signed attestations

## Transform vocabulary

Hardening steps are pluggable primitives: `injectCA`, `rewritePackageSources`, `setTimezone`
(e.g. `setTimezone: { zone: Europe/Paris }`), `dropSetuid`, `setHealthcheck`, `setLabels`, and
two that change what the image does, `setUser` and `removePackages` (see the
[hardened runtime example](../reference/examples/hardened-runtime.md)). Adding a primitive is a
single self-contained compiler in `knock/domain/transforms/steps.py`.

`upgradePackages` is not a transform: it belongs to `remediate:`, which also accepts
`rewritePackageSources` and `setUser`, and runs only on a
[remediation order](../reference/glossary.md#remediation).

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

The **same signer** also covers the **`knock attach` path**: with `KNOCK_ATTEST_SIGNER` set and a
threshold (`--fail-on`), each ingested scan is attached as the raw SARIF referrer *and* judged.
The result is signed over the image digest, in the same format as a
[verdict](#the-admission-verdict), with the threshold as its policy. It is not a verdict: `knock
verify` reads it as `scan-threshold`. A downstream admission controller can then *require* a passed
result, not merely read an annotation. A copy with no scan carries its signed `dependency/v1` lineage and its
SBOM, no scan result.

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

## The admission verdict

Right after the report, knock signs the verdict reached on it, as a SLSA Verification Summary
Attestation (`https://slsa.dev/verification_summary/v1`). A reader such as Kyverno requires a
standard predicate, not a knock schema.

| VSA field | What knock writes at admission |
| --- | --- |
| `verifier.id` | `KNOCK_ATTEST_BUILDER_ID` |
| `verifier.version` | regis and each analyzer tool, from the report's `producers` |
| `timeVerified` | the report's `request.timestamp`: a verdict is never younger than its findings |
| `timestamp` | when knock signed the verdict, which orders the verdicts of one digest (not a SLSA field) |
| `resourceUri` | `oci://<destination>@<digest>`: a reader refuses the verdict in another repository ([ADR 0078](../architecture/decisions/0078-a-verdict-holds-in-the-repository-it-names.md)) |
| `policy` | the `source` URI and digest of the report's first playbook (`playbooks[0]`), else its `ruleset_hash` |
| `inputAttestations` | the signed report: its predicate type and the digest of its canonical JSON |
| `verificationResult` | `PASSED`: the orchestrator approved the image and its report concludes `accepted` |
| `verifiedLevels` | `REGIS_TIER_<tier>` when the report earned a tier |

A report that names no playbook cannot back a verdict, so the operation is withheld
(`report-mismatch`). So is a report judged on several playbooks: the verdict names only one, and
would hide what the others said.

knock signs `PASSED` only when the report concludes `accepted`. It reads that conclusion and derives
none from the tier or the rules: knock judges nothing. A report that concludes otherwise, or carries
no conclusion, is withheld (`conclusion-mismatch`)
([ADR 0077](../architecture/decisions/0077-sign-only-what-the-report-concludes.md)). So is a report
dated more than 5 minutes ahead of knock's clock (`report-future-dated`): readers would refuse its
verdict.

The verdict has no expiry field: the reader refuses one older than it
tolerates (`knock verify --require verdict --max-age`). See the
[schema](../reference/schemas/verification-summary.md),
[the Kyverno example](../reference/examples/admission.md) and
[ADR 0071](../architecture/decisions/0071-the-verdict-is-a-slsa-vsa.md).

### The verdict of a re-judgment

An orchestrator can judge a placed image again, for example when a playbook changed. It hands knock
the placed digest, the report and the result. `knock sign-verdicts` signs the report, then a new
verdict that cites it, `PASSED` or `FAILED`, next to the ones the digest carries. The image, its tag and its signature do
not change.

- **A re-judgment confirms or withdraws an admission**, and never replaces one. knock signs `PASSED`
  only on an image that carries the admission signature, and `FAILED` on any placed image.
- **The last verdict signed wins**, by `timestamp`. `timeVerified` cannot order them: a playbook
  replayed on the report of the admission gives the same one.
- **A date in the future is refused.** When the last verdict has a `timestamp` or a `timeVerified`
  more than 5 minutes ahead of the reader's clock, the reader refuses the image. It does not fall
  back on the verdict before.
- **The age is still the age of the findings.** Judging again without a new analysis does not make a
  verdict fresh for `--max-age`.
- **The orchestrator signs with its own key.** A reader that must see its refusals has to trust that
  key (`KNOCK_ATTEST_VERDICT_SIGNERS`, or an attestor in Kyverno). The key never counts as an
  admission: a reader also requires the image signature, as `knock verify` does by default
  ([ADR 0076](../architecture/decisions/0076-require-the-admission-with-the-verdict.md)).
- **The report must conclude the same**: `accepted` for `PASSED`, `refused` for `FAILED`. An
  inconclusive report changes nothing, and the last verdict signed stays in force.
- **The report must be about the image**, or about the source whose verdict it inherits. knock reads
  that link in the lineage signed at placement.

See [Sign the verdict of a re-judgment](../how-to/sign-a-rejudgment.md), the
[threat model](threat-model.md) for what each key can forge, and
[ADR 0075](../architecture/decisions/0075-the-last-verdict-signed-wins.md).

## An image admitted in place

`knock admit` admits an image that is already in the registry, such as one built in-house. It signs
the report, the verdict and the image on that same digest, as any admission does. knock did not place
the image, so there is no stamp, no lineage and no SBOM from knock.

A signed statement says so, an in-toto SCAI attribute report
([schema](../reference/schemas/in-place-report.md)):

```json
{ "attributes": [{ "attribute": "ADMITTED_IN_PLACE" }] }
```

It says that the image was judged, and nothing of its origin. To know how it was built, read the
provenance of its own build. See [Admit an image where it is](../how-to/admit-in-place.md) and
[ADR 0079](../architecture/decisions/0079-admit-an-image-where-it-is.md).

## An image placed by exception

A person may place an image despite its verdict. The approved plan then marks the operation with an
`exception`: who decided (`by`), why (`why`) and when (`at`). knock places and stamps the image,
attaches its SBOM, and signs the exception on the placed digest. It signs neither the image nor a
verdict, so `knock verify --require verdict` and `--require image-signature` both refuse it.

The attestation is an in-toto SCAI attribute report (`https://in-toto.io/attestation/scai/v0.3`),
not a knock predicate:

```json
{
  "attributes": [
    {
      "attribute": "PLACED_BY_EXCEPTION",
      "conditions": {
        "by": "jane.doe@example.com",
        "why": "Blocking an incident; the fixed release is due next week.",
        "at": "2026-10-10T16:13:29Z"
      }
    }
  ]
}
```

`knock verify --require exception` reads it back. An image placed without a verdict and without a
decision has no such attestation. The names and the rationale are readable by anyone who can pull
the image, and by anyone at all when the signer writes to a public transparency log. See the
[schema](../reference/schemas/exception-report.md), the
[gate example](../reference/examples/gate.md#placing-an-image-by-exception) and
[ADR 0074](../architecture/decisions/0074-place-by-exception.md).
