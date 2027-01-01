# Configuration

Each field is set as `KNOCK_<FIELD>` (the property name upper-cased). JSON-typed fields (`registries`, `transform_ca_certs`, `transform_package_mirrors`, `retention`) take a JSON value whose shape is documented in the [schemas](schemas/README.md) section. The machine-readable contract is [`config.schema.json`](config.schema.json).

Telemetry has no `KNOCK_*` variable: see [Trace plans, placements and rebuilds](../how-to/trace-operations.md).

| Variable | Type | Default | Description |
| --- | --- | --- | --- |
| `KNOCK_LABEL_PREFIX` | string | `io.knock` | Prefix for knock's own provenance annotations; empty ⇒ no knock labels (OCI-standard keys only). Refused under `io.regis`, which policies write through their template. |
| `KNOCK_REGISTRIES` | JSON object | `{}` | JSON map of logical registry name → `RegistryConfig`. At least one is needed to reconcile. |
| `KNOCK_LOG_FORMAT` | string | `text` | Log output format: `text` or `json`. |
| `KNOCK_LOG_LEVEL` | string | `INFO` | Minimum log level. |
| `KNOCK_DRY_RUN_TAGS` | boolean | `false` | Skip image copies / pushes. |
| `KNOCK_DRY_RUN_DELETIONS` | boolean | `false` | Skip deletions. |
| `KNOCK_DELETION_MODE` | string | `purge` | Global baseline of the deletion-mode cascade. |
| `KNOCK_RETENTION` | JSON object | `(unset)` | Global tier of the retention cascade (a JSON `Archive`); unset ⇒ retention off everywhere. |
| `KNOCK_WORK_DIR` | string | `/tmp/knock-work` | Scratch directory for build contexts. |
| `KNOCK_TRANSFORM_CA_CERTS` | JSON object | `{}` | JSON map of name → CA source, resolved by the `injectCA` transform. |
| `KNOCK_TRANSFORM_PACKAGE_MIRRORS` | JSON object | `{}` | JSON map of name → package mirror, resolved by `rewritePackageSources`. |
| `KNOCK_BUILD_PLATFORM` | string | `linux/amd64` | Platform of a rebuild whose policy declares no `platforms`. |
| `KNOCK_SBOM_FORMATS` | JSON list | `["spdx-json"]` | SBOM formats syft emits on every placed image (copy and rebuild), as a JSON list. Allowed: spdx-json, cyclonedx-json. Non-empty — the knob chooses which formats, never whether (always-on coverage). |
| `KNOCK_MAX_CONCURRENCY` | integer | `4` | Max parallel registry operations per run: tag operations, and `knock audit` reads (`--concurrency` overrides it; `1` = sequential). |
| `KNOCK_ATTEST_SIGNER` | string | `(empty)` | Signing mode for SLSA attestations on the rebuild path; empty ⇒ off. |
| `KNOCK_ATTEST_KEY_REF` | string | `(empty)` | KMS URI (`kms`) or key path (`key`). |
| `KNOCK_ATTEST_FULCIO_URL` | string | `(empty)` | Keyless CA URL; required for `keyless` unless `KNOCK_ATTEST_PUBLIC_SIGSTORE=true`; blank ⇒ no CA for `kms`/`key`. |
| `KNOCK_ATTEST_REKOR_URL` | string | `(empty)` | Transparency-log URL; required for `keyless` unless `KNOCK_ATTEST_PUBLIC_SIGSTORE=true`; blank ⇒ no log for `kms`/`key`. |
| `KNOCK_ATTEST_REKOR_API_VERSION` | integer | `1` | Major API version of the Rekor log: `1`, or `2` for a Rekor v2 (tile-backed) log, which needs `KNOCK_ATTEST_TSA_URL` for `keyless`. |
| `KNOCK_ATTEST_TSA_URL` | string | `(empty)` | RFC 3161 timestamp authority URL; blank ⇒ no timestamp. |
| `KNOCK_ATTEST_TRUSTED_ROOT` | string | `(empty)` | Path to a Sigstore trusted root (JSON) for a private instance without a TUF mirror, passed to cosign when signing and verifying; blank ⇒ cosign's own root. |
| `KNOCK_ATTEST_PUBLIC_SIGSTORE` | boolean | `false` | Let `keyless` use the public Sigstore instance for each blank URL. Every signature then writes a public, permanent Rekor entry. No effect on `kms`/`key`. |
| `KNOCK_ATTEST_BUILDER_ID` | string | `(empty)` | URI identifying this knock builder. |
| `KNOCK_ATTEST_VERIFY_IDENTITY` | string | `(empty)` | Keyless verify identity regexp (KNOCK_ATTEST_VERIFY_IDENTITY). |
| `KNOCK_ATTEST_VERIFY_OIDC_ISSUER` | string | `(empty)` | Keyless verify OIDC issuer (KNOCK_ATTEST_VERIFY_OIDC_ISSUER). |
| `KNOCK_ATTEST_ADMISSION_SIGNER` | JSON object | `(unset)` | JSON object naming who signs the images at admission, when it is not `KNOCK_ATTEST_SIGNER`: `{"key": "<public key file or KMS URI>"}` or `{"identity": "<regexp>", "oidc_issuer": "<URL>"}`. Set it where `knock sign-verdicts` runs with the key of whoever judges again. The image signature is then checked against this signer only, and its verdicts and lineage are trusted too. |
| `KNOCK_ATTEST_VERDICT_SIGNERS` | JSON list | `[]` | JSON list of the signers trusted next to `KNOCK_ATTEST_SIGNER`, each `{"key": "<public key file or KMS URI>"}` or `{"identity": "<regexp>", "oidc_issuer": "<URL>"}`. `knock verify` reads their verdicts, and `knock sign-verdicts` the lineage they signed. Never used for the image signature. |
| `KNOCK_ADMIT_IN_PLACE` | JSON list | `[]` | JSON list of the repositories whose images `knock admit` may admit where they are, without a copy. Each value is a host, a namespace or a repository, e.g. `["registry.example/apps"]`. Empty ⇒ `knock admit` refuses every image: the only way in is a policy. |
| `KNOCK_VERIFY_REMAP_IDENTITY` | JSON list | `[]` | JSON list of the replicas `knock verify` reads, each `{"prefix": "<where images are read>", "signed_prefix": "<what their verdicts name>"}`. A verdict must name the repository it is read in: name here a registry that replicates another one. Each value is a host, a namespace or a repository. Same meaning as `remapIdentity` in containers-policy.json(5). |
| `KNOCK_USAGE_ORACLE_CMD` | string | `(unset)` | Executable speaking the usage-oracle contract; required to run `knock purge`. |
| `KNOCK_USAGE_ORACLE_TIMEOUT` | integer | `30` | Per-query timeout (seconds) for the usage oracle. |
| `KNOCK_PURGE_MIN_IDLE_DAYS` | integer | `(unset)` | Idle window `knock purge` requires before reaping a marked tag. |
