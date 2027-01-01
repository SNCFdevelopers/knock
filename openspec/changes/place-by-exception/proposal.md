---
summary: >-
  An approved plan can mark an operation as an exception, with the person, the rationale and the
  date. knock places the image without admitting it, and signs the exception on it.
---

# Proposal

## Why

- A person may place an image despite its verdict. ADR 0072 calls it placed, not admitted.
- Under an `admit: true` policy, knock can only admit an operation with its report or withhold it.
- An image placed by hand instead has no stamp, no SBOM, and no trace of the decision.

## What Changes

- A plan operation accepts `exception: {by, why, at}`, in place of `evidence`.
- knock places and stamps the image, attaches its SBOM, and signs the exception as an in-toto SCAI
  v0.3 attribute report. It signs neither the image nor a verdict.
- `knock verify --require exception` passes on such an image.

## Not in this change

- An exception on a staged entry. The plan's exception names the source digest, and `promote` still
  requires a report.
- `knock audit`: it reads no signed content.

## Impact

- Code: `domain/placement_exception.py`, the gate, the registry planner, the publisher, `verify`.
- Docs: ADR 0074, attestations, the gate example, the verify guide, the glossary, the schemas.
- uske #178 writes the exception in the plan.
