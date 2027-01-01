# Cross-cutting Concepts

## The MirrorPolicy contract

A product declares its imports as a `MirrorPolicy` YAML document. This declarative schema is the
contract — prefer extending it over adding imperative branching. It is a Pydantic model published
as a **JSON Schema** (`mirror_policy_json_schema()`) so policy files get editor and CI validation.

Copy example (`docs/examples/reference/busybox`):

```yaml
apiVersion: knock.io/v1alpha1
kind: MirrorPolicy
metadata:
  name: busybox
spec:
  artifactType: image
  source:
    registry: docker.io
    repository: library/busybox
  imports:
    - name: stable
      owners:
        - group:default/platform   # stamped (comma-joined) as io.knock.owners
      tags:
        includeRegex: "^1\\.3[78]\\.\\d+$"   # $-anchored: skip the -glibc/-musl variants
        aliases:
          - "{major}.{minor}"     # 1.37 → highest 1.37.z
          - "latest"              # → highest overall
      destinations:
        - project: demo
          repository: busybox
```

Rebuild example with regional variants (`docs/examples/reference/debian-tz`):

```yaml
spec:
  source: { registry: docker.io, repository: library/debian }
  imports:
    - name: slim
      tags: { semverOnly: false, includeRegex: "^bookworm-slim$" }
      variants:
        - { name: eu, suffix: "-eu", transform: [ { setTimezone: { zone: Europe/Paris } } ] }
        - { name: us, suffix: "-us", transform: [ { setTimezone: { zone: America/New_York } } ] }
      destinations:
        - { project: demo, repository: debian }
```

Schema shape (top level): `apiVersion`, `kind`, `metadata` (`name`, `labels`), `spec`. `spec`
carries `artifactType` (`image` | `helmChart` | `generic`), `source` (`registry`, `repository`),
optional `defaults`, and `imports[]` (≥ 1). Each import has `tags` (a `TagSelection`),
`destinations[]`, and optional `transform[]`, `remediate[]`, `archive`, `platforms[]`, `variants[]`. `defaults`
merge into each import — maps (`tags`, `archive`) shallow-merge on *explicitly-set* fields, lists
(`transform`, `destinations`, `platforms`) replace wholesale. `artifactType: generic` forbids
transforms.

**Transforms are named, portable references** — `injectCA: {certs: [corp]}`,
`rewritePackageSources: {mirror: internal}` — not org-specific scripts. The names (`corp`,
`internal`) resolve to org data (cert paths/PEM, mirror URLs) from `KNOCK_*` config at runtime,
which is what keeps this public repo generic.

## Pluggable transform steps

The rebuild vocabulary lives in `domain/transforms/`, designed so **one new step = one
self-contained class + one registry entry**, with zero edits to the I/O layer:

- `base.py` — the pure contracts: `TransformStepCompiler` (an ABC with `name`, a Pydantic
  `params_model`, `resource_refs()`, `fragment()`), plus `Fragment`, `ResourceRef`,
  `ResolvedResource`, `ContextFile`.
- `steps.py` — the nine built-ins. `transform:` accepts all of them but `upgradePackages`;
  `remediate:` accepts `rewritePackageSources`, `upgradePackages` and `setUser`. `STEPS_BY_ROLE`
  in `render.py` holds the two lists.
- `registry.py` — `DEFAULT_REGISTRY`, an explicit tuple of built-ins plus name lookup.
- `render.py` — `validate_transform_steps`, `render` (assemble the Dockerfile + context files),
  and `transform_version` (the content hash that drives change detection). There is **no
  `if step.name == …`** anywhere — all dispatch goes through the registry.
- `schema.py` — derives the published JSON Schema for the step vocabulary (a discriminated
  `oneOf`) from the registry; never hand-written.

A step declares *what resources it needs* (`ResourceRef(kind, name)`); the application layer
resolves those refs to data. This seam keeps the step vocabulary pure (in `domain/`) and resource
resolution in the I/O layer.

## Provenance stamp — the label is the product

`domain/stamp.build_stamp_annotations(...)` builds the annotation dict baked onto every imported
or derived image. Standard facts use **OCI-standard keys** (any scanner reads them for free); only
the genuinely novel transformation lineage uses the `io.knock.*` namespace (prefix configurable
via `KNOCK_LABEL_PREFIX`, default `io.knock`; an empty prefix ⇒ no knock labels at all).

Emitted (OCI standard; all but `.revision` are always present):

- `org.opencontainers.image.revision` — the source-declared revision, **propagated** from the source
  image's own `.revision` (manifest annotation, else config label; annotation wins) and **omitted**
  when the source declares none. It is the SCM revision of the packaged software (OCI semantics), never
  a fabricated digest.
- `org.opencontainers.image.base.name` — `{registry}/{repository}:{tag}`
- `org.opencontainers.image.base.digest` — source digest (the **idempotency key** reconcile reads
  back)
- `org.opencontainers.image.created`

With a non-empty prefix (knock identity + lineage):

- `{prefix}.artifact.type`, `{prefix}.policy`, `{prefix}.import`, `{prefix}.variant`
- `{prefix}.owners` (comma-joined list of Backstage entity-ref strings, e.g.
  `group:default/payments,group:default/data`; sourced from the `owners` field on `Defaults`
  or `ImportProfile`; omitted when none are declared)
- `{prefix}.transform.steps`, `{prefix}.transform.version` (only when a transform ran)

Declared by the policy, copied as is next to the stamp (`template.metadata.annotations`, ADR 0066):
`org.opencontainers.image.source`, the URL of the source code. knock does not know it for an image,
so it never writes one of its own. With a git source, knock stamps the URL it fetched. The policy
model refuses any other key, and the stamp is written over the template.

knock writes nothing under `io.regis`, and leaves the upstream's keys there as they are: regis
reads them as the producer's word. What the operator declares for regis (`spec.declarations`)
goes in a signed attestation instead, `https://regis.dev/predicate/declarations/v1` (ADR 0068,
built by `domain/declarations.py`). knock attests it on each image it places, and again on a
digest it keeps when the declarations change.

**Deliberately not stamped:** no registry / location fact (the same digest lives in many
registries — a runtime fact resolved downstream). Immutable build facts on the artifact;
mutable org facts stay out. The three-level identity is `policy → import → variant`.

Heavy, signed provenance (**SLSA / in-toto attestations**) is **implemented across every path**
via `AttestorPort` → `CosignAdapter` (the pure builder is `domain/attestation.py`): cosign attaches
a signed DSSE attestation as an OCI referrer to the produced digest. A rebuild is signed as SLSA
Provenance v1 with knock's build type `https://knock.dev/buildtypes/transform/v1`, a copy as SLSA
Dependency Ingestion Provenance `https://slsa.dev/dependency/v1`, a draft (ADR 0069). Coverage is complete — **copy,
rebuild, and already-mirrored (backfill)**: every placed image is signed, not just the rebuilt ones,
and a tag that was mirrored before signing was turned on is back-filled on the next reconcile (the
`attested` flag on recorded mirror state drives that stage, so it costs one referrer probe only when
signing is configured). `knock attach` likewise signs the scan result as an in-toto **scan**
attestation when a signer is set. Signing is **off by default** (`KNOCK_ATTEST_SIGNER=""`) and
supports `keyless` (Fulcio/Rekor), `kms`, and `key` signers — so a registry with no signing config
still gets the annotation stamp, and turning attestation on adds the signed layer without changing
the stamp. See the SLSA attestation spec under `docs/superpowers/specs/`.

**Package-level SBOM (both paths).** Beyond the annotation stamp and the signed attestation, every
image knock places carries a **package-level SBOM** — SPDX and/or CycloneDX — generated by a
standalone `syft` invocation once the image is stamped, before its tag is written (ADR 0073). syft
scans the stamped image by digest, emitting one document per
configured format (`KNOCK_SBOM_FORMATS`, default `["spdx-json"]`, also accepts
`"cyclonedx-json"`); each document is attached as an **OCI referrer** (discoverable via the standard
`list_referrers` API, `artifactType` = OCI media type of the SBOM format). The SBOM is what lifts
blast-radius from base-image granularity (the `.base.digest` annotation) to **package** granularity
— package inventory down to nested application dependencies (a `log4j-core` shaded in a fat-JAR is
caught). Always-on on **both** paths; `KNOCK_SBOM_FORMATS` is validated non-empty so the knob
chooses format, never whether. See the SBOM-generation spec and ADRs 0029 + 0034.

Fulcio/Rekor are passed to cosign via a generated **signing-config** file (cosign v3 enables the
signing-config by default and rejects the older `--fulcio-url`/`--rekor-url`/`--tlog-upload` flags);
the empty config is the air-gapped path (`--key` signer, no transparency log).

## Tag selection & expansion

The pure planning pipeline, all in `domain/`:

- `semver.py` — semver parsing / ordering of tags (non-semver sorted to a stable tail).
- `selection.py` — `(includeRegex − excludeRegex)`, drop non-semver if `semverOnly`, then union
  explicit `names` that exist upstream (names bypass the filters).
- `aliases.py` — resolve moving-tag aliases from templates (`{major}` / `{minor}` / `{patch}`,
  named captures, literal `latest`), each pointing at the highest matching tag.
- `policy_merge.py` — merge `defaults` into each import → `ResolvedImport`.
- `platforms.py` — OCI platform strings: validation pattern, `arm64` ≡ `arm64/v8`, which
  requested platforms a source lacks, set comparison for platform drift.
- `variants.py` — expand variants into `(name, suffix, transform)` triples (an implicit `default`
  if none are declared).
- `expand.py` — combine selection + aliases + variants into an `ExpandedImport` (the suffix is
  carried here, applied later by reconcile).
- `reconcile.py` — compute the `to_import` / `to_update` / `to_delete` plan (pure; source state,
  mirror state, and `now` are all inputs).
- `collision.py` — fail fast if two policies write the same alias to the same destination repo.
- `sharding.py` — stable SHA-256 assignment of policies (`reconcile`) and repositories (`audit`) to
  shards (`policy_shard` / `owns`) for horizontal scale-out across pods.

## Error model & exit codes

`knock/errors.py` defines the `KnockError` hierarchy; `exit_code_for(exc)` walks the exception's
MRO and returns the first matching branch's code:

```mermaid
flowchart LR
    base["<b>KnockError</b><br/><i>base</i>"]
    dom["<b>DomainError</b> — exit 1<br/>business / validation"]
    adp["<b>AdapterError</b> — exit 2<br/>infra / external dependency"]
    cfg["<b>ConfigError</b> — exit 3<br/>missing / invalid configuration"]
    intl["<b>InternalError</b> — exit 4<br/>bug / assertion"]
    pol["PolicyValidationError"]
    scan["ScanReportError"]
    fmt["UnknownFormatError"]
    reg["RegctlError"]
    bk["BuildkitError"]
    cos["CosignError"]
    orc["UsageOracleError"]

    base --> dom
    base --> adp
    base --> cfg
    base --> intl
    dom --> pol
    dom --> scan
    dom --> fmt
    adp --> reg
    adp --> bk
    adp --> cos
    adp --> orc

    classDef leaf fill:#eef1f5,stroke:#69707a,color:#1f2933;
    class pol,scan,fmt,reg,bk,cos,orc leaf;
```

Anything not under `KnockError` (e.g. a stray `KeyError`) ⇒ exit 4. Pydantic `ValidationError` /
settings errors ⇒ exit 3 (config). When `reconcile` accumulates per-policy failures, the process
exit code is the **worst** (max) of the failed policies' codes (`report_exit_code`). There is no
retry logic in the adapters: they shell out and surface failures immediately. `knock audit` attempts
each failed read a second time, in its use case (ADR 0065).

## Configuration

`config.py` is the only place `os.environ` is read (Pydantic Settings, prefix `KNOCK_`). Key vars:

- `KNOCK_LABEL_PREFIX` (default `io.knock`)
- `KNOCK_REGISTRIES` — a JSON roster mapping a logical name → registry (`host`, optional
  `username` / `password`, `tls_verify`, `ca_cert`)
- `KNOCK_TRANSFORM_CA_CERTS`, `KNOCK_TRANSFORM_PACKAGE_MIRRORS` — JSON rosters the transform refs
  resolve against
- `KNOCK_BUILD_PLATFORM` (default `linux/amd64`), `KNOCK_WORK_DIR`
- `KNOCK_LOG_FORMAT` / `KNOCK_LOG_LEVEL`, `KNOCK_DRY_RUN_TAGS` / `KNOCK_DRY_RUN_DELETIONS`
- `KNOCK_ATTEST_*` — SLSA/in-toto signing (off by default): `KNOCK_ATTEST_SIGNER`
  (`""` | `keyless` | `kms` | `key`), `KNOCK_ATTEST_KEY_REF` (required for `kms`/`key`),
  `KNOCK_ATTEST_FULCIO_URL` / `KNOCK_ATTEST_REKOR_URL` (both required for `keyless`, unless
  `KNOCK_ATTEST_PUBLIC_SIGSTORE=true`: ADR 0067), `KNOCK_ATTEST_BUILDER_ID`
- `KNOCK_PURGE_MIN_IDLE_DAYS` — the idle window `knock purge` requires before reaping a marked tag

Nested registry / cert / mirror configs are JSON sub-objects inside their env var (not separate
env prefixes). Resolver helpers (`resolve_registry`, `resolve_ca_certs`, `resolve_mirror`) raise
`ConfigError` (exit 3) on unknown names; a destination's `registry` may be omitted only when
exactly one registry is configured.

**Registry trust vs image hardening are separate concerns:** `RegistryConfig.ca_cert` (TLS trust
for *talking to* a registry, path-only) is deliberately distinct from `transform_ca_certs` (CAs
*baked into* rebuilt images).

## CLI

Six commands (`knock …`):

- **`reconcile <directory> [--dry-run] [--verbose]`** — load every `*.yml` / `*.yaml` policy in
  the directory, reconcile them, render a report to **stdout** (text or JSON) while a structured
  event journal goes to **stderr**, and exit with `report_exit_code`.
- **`purge [--registry NAME] [--apply]`** — the reference reaper: walk `pending-deletion` marks and
  delete tags not seen in production within `KNOCK_PURGE_MIN_IDLE_DAYS` (resolved against a usage
  oracle). Dry-run by default; `--apply` actually deletes (still gated by `KNOCK_DRY_RUN_DELETIONS`).
- **`attach <image-ref> --report <file|-> [--format F] [--registry NAME] [--output text|json]
  [--fail-on SEVERITY]`** — ingest a scan report produced upstream and attach it as a stamped (and,
  when a signer is set, signed) OCI referrer on the image. `--registry` authenticates against a
  roster entry (parity with `reconcile`, overriding ref host-matching); `--fail-on <severity>` turns
  the command into a CI gate — exit non-zero on any finding at or above the threshold (the first
  enforcement lever).
- **`audit [--registry NAME] [--fail-on-uncovered] [--signed] [--fail-on-unsigned] [--sbom]
  [--concurrency N] [--shard-index I --shard-count N] [--limit N]`** —
  coverage-gap report: walk the registry and list images that do **not** carry knock's stamp;
  `--fail-on-uncovered` makes it a CI gate. `--signed` additionally probes each stamped image for a
  signed-attestation referrer (reporting `signed` / `unsigned`), and `--fail-on-unsigned` gates on it
  (implying `--signed`). `--sbom` likewise probes for a package-SBOM referrer (reporting
  `with_sbom` / `without_sbom`) — observational only, no gate.
- **`gc [--registry NAME] [--keep N] [--older-than-days D] [--apply]`** — garbage-collect superseded
  scan-result referrers across the roster: keep the N newest per `(tool, format)` older than the grace
  window and collect the rest. The decision is purely temporal (no usage oracle). Dry-run by default;
  `--apply` deletes.
- **`version`** — print the installed version.

(`cli/render.py` is the shared report formatter, not a separate command.)
