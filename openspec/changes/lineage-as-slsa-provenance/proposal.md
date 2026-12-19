---
summary: >-
  knock signs a rebuild's lineage as SLSA Provenance v1 with its own build type, and a copy's
  as SLSA dependency/v1 (draft). transform/v1 is gone. regis reads the source from both in the
  same release.
---

# Proposal

Issue served: SNCFdevelopers/knock#390.

## Why

- knock signs its lineage in its own predicate, `https://knock.dev/predicate/transform/v1`. A
  verifier that reads SLSA (Kyverno, `slsa-verifier`, regis) has to learn knock's schema to read
  what was built from what.
- SLSA Provenance v1 has a field for each fact of a rebuild: build type, parameters, resolved
  dependencies, builder.
- A copy is not a build. A provenance with an empty build would let a verifier that requires a
  provenance take a copy for a rebuild.

## What Changes

- **BREAKING** for `main` only, nothing is deployed: `transform/v1` is no longer written.
- A rebuild is signed as `https://slsa.dev/provenance/v1`, build type
  `https://knock.dev/buildtypes/transform/v1`:
  - `externalParameters`: `policy`, `import`, `variant`, `steps`, `remediation`
    (`steps`, `epoch`, `skipped[{name, reason, sourceUser}]`);
  - `internalParameters`: `transformVersion`;
  - `resolvedDependencies`: one entry named `source`, `uri` `oci://<source repository>`, the
    source digest;
  - `runDetails.builder.id`: `KNOCK_ATTEST_BUILDER_ID`, or `https://knock.dev/builders/unnamed`
    when blank, since SLSA requires one; `runDetails.metadata.startedOn`: the run time.
- A copy is signed as SLSA Dependency Ingestion Provenance, `https://slsa.dev/dependency/v1`
  (working draft), level-1 fields: `ingestor.id` (builder id), `ingestionPlatform.id`
  (`https://knock.dev`), `upstream` (`registry` `oci://<host>`, `name`, `version` = source tag,
  `digest`), `ingestion` (`timestamp`, `path` `oci://<destination>:<tag>`), plus `knock`
  (`policy`, `import`, `variant`).
- `promote` checks for the provenance on a staged rebuild.
- Both shapes are published as JSON Schemas under `docs/reference/schemas/`.

## Not in this change

- Merging BuildKit's provenance with knock's. BuildKit's stays in the image index, unsigned: it
  says how the layers were built. knock's says why and from which source. A reader tells them
  apart by the signature and the build type.
- regis: it reads the source from the provenance and from `dependency/v1` in its own pull request,
  shipped in the same release.

## Impact

- Code: `domain/attestation.py`, the registry reconcile, `promote`.
- Docs: explanation, how-tos, the attested example, the schemas, ADRs 0006 and 0069, arc42
  section 8.
- uske's kind bench reads `transform/v1` in `deploy/kind/attestations.sh`: it follows when it
  takes this knock release.
