---
summary: >-
  knock admit signs the report, the verdict and the image on a digest already in the registry, without
  copying it.
---

# Proposal

Issue served: SNCFdevelopers/knock#435.

## Why

- knock admits only the images it copies or rebuilds. An in-house image has to be copied, and its
  digest changes.
- A cluster that requires an admission for a whole registry refuses every other image.

## What Changes

- A new command, `knock admit`, admits an image on its own digest, in the repositories that
  `KNOCK_ADMIT_IN_PLACE` declares.
- It signs a statement that knock did not place the image.
- `knock audit --in-place` tells these images from the gaps.

## Not in this change

- An SBOM for these images.
- Any change in `uske`, whose census does not know these admissions.

## Impact

- Code: `domain/in_place.py`, `use_cases/admit.py`, `cli/admit.py`, `use_cases/publisher.py`,
  `use_cases/audit.py`, `config.py`.
- Docs: ADR 0079, a guide, attestations, the threat model, the audit guide, the glossary, the roadmap.
