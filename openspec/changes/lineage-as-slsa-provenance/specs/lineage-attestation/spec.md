## ADDED Requirements

### Requirement: knock signs a rebuild's lineage as SLSA Provenance v1

When a signer is configured, knock SHALL sign the lineage of each image it rebuilds as an in-toto
statement of predicate type `https://slsa.dev/provenance/v1`, whose `buildDefinition.buildType`
is `https://knock.dev/buildtypes/transform/v1`. `externalParameters` SHALL carry the policy,
import, variant, resolved steps and, when ordered, the remediation. `internalParameters` SHALL
carry the transform version. `resolvedDependencies` SHALL hold the source repository as
`oci://<repository>` with the source digest, named `source`. `runDetails.builder.id` SHALL be
the configured builder id, or `https://knock.dev/builders/unnamed` when none is configured.

#### Scenario: A rebuild carries a provenance

- **WHEN** knock rebuilds an image through a transform with a signer configured
- **THEN** the image carries a signed `https://slsa.dev/provenance/v1` statement whose build type
  is `https://knock.dev/buildtypes/transform/v1` and whose `source` dependency is the source
  repository and digest

#### Scenario: A remediation is recorded apart from the transform steps

- **WHEN** the plan orders a remediation on a rebuild
- **THEN** `externalParameters.remediation` holds its steps and epoch, and
  `externalParameters.steps` holds the transform steps only

### Requirement: knock signs a copy's lineage as SLSA dependency/v1

When a signer is configured, knock SHALL sign the lineage of each image it copies without a
transform as an in-toto statement of predicate type `https://slsa.dev/dependency/v1`, holding
the level-1 fields of the draft: `ingestor`, `ingestionPlatform`, `upstream` (registry,
repository, tag, digest) and `ingestion` (time, destination), plus knock's policy, import and
variant under `knock`. knock SHALL NOT
sign a SLSA provenance for a copy.

#### Scenario: A copy carries no provenance

- **WHEN** knock copies an image with no transform and a signer configured
- **THEN** the image carries a signed `dependency/v1` statement and no knock-signed provenance

### Requirement: promote requires the provenance of a staged rebuild

`knock promote` SHALL refuse a staged entry whose destination digest carries no verified
`https://slsa.dev/provenance/v1` statement when a signer is configured.

#### Scenario: A staged rebuild without its provenance is refused

- **WHEN** promote copies a staged digest whose provenance does not verify
- **THEN** the entry is refused and its tag is not written
