# 69. A rebuild's lineage is a SLSA provenance, a copy's a SLSA dependency statement

Date: 2026-12-19

## Status

Proposed

Amends [6. SLSA / in-toto attestation](0006-slsa-attestation.md): `transform/v1` is no longer
written.

## Context

knock signed its lineage in its own predicate, `https://knock.dev/predicate/transform/v1`. A
verifier that reads SLSA (Kyverno, `slsa-verifier`, regis) had to learn knock's schema. SLSA
Provenance v1 has a field for each fact of a rebuild. Nothing is deployed: the contract changes
without a migration.

## Decision

- **A rebuild** is signed as `https://slsa.dev/provenance/v1`, with knock's build type
  `https://knock.dev/buildtypes/transform/v1`. Policy, import, variant, steps and remediation go
  in `externalParameters`; the transform version in `internalParameters`; the source in
  `resolvedDependencies`, named `source`; the builder id in `runDetails.builder.id`.
- **A copy** is signed as SLSA Dependency Ingestion Provenance, `https://slsa.dev/dependency/v1`,
  level-1 fields: `ingestor` (the builder id), `ingestionPlatform` (`https://knock.dev`),
  `upstream` (`oci://<host>`, repository, tag, digest), `ingestion` (time, destination). knock's
  policy, import and variant go under `knock`; the draft tells consumers to ignore unknown fields.
  A copy is not a build: a provenance with an empty build would let a verifier that requires a
  provenance take a copy for a rebuild. A small knock predicate was the alternative; the draft
  names knock's role exactly, and nothing is deployed, so following it costs nothing.
- **BuildKit's provenance stays**, unsigned in the image index: how the layers were built. knock's
  says why and from which source. Two documents, not one.

## Consequences

- A reader that only wants the upstream reads `resolvedDependencies[name=source]` on a rebuild
  and `upstream` on a copy. regis does both, from the same release.
- The draft may change or be dropped: knock then follows it, or falls back on a predicate of its
  own. Scans and policy results stay out of it: the verdict is a VSA (#389).
- `KNOCK_ATTEST_BUILDER_ID` left blank gives `https://knock.dev/builders/unnamed`: SLSA requires a
  builder id.
- A digest's provenance and a SLSA tool agree on the predicate type; the build type tells knock's
  apart.

Full design: `openspec/changes/lineage-as-slsa-provenance/proposal.md`.
