# 74. Place an image by exception

Date: 2027-01-01

## Status

Proposed.

Completes [72. Only a judged artifact is admitted](0072-only-a-judged-artifact-is-admitted.md).
Builds on [51. Gate between plan and apply](0051-gate-between-plan-and-apply.md).

## Context

A person may decide to place an image despite its verdict. By ADR 0072, that image is placed, not
admitted. knock had no way to do it: under an `admit: true` policy, an approved operation is admitted
with its report, or withheld. The image was then placed by hand, without a stamp or an SBOM, and
nothing on it said that a person decided it.

## Decision

- **An approved plan marks an operation with `exception: {by, why, at}`**, in place of `evidence`.
  knock places and stamps the image, attaches its SBOM, and signs the exception before the tag.
- **knock signs neither the image nor a verdict.** Every reader that requires an admission still
  refuses the image.
- **The predicate is in-toto SCAI v0.3**, with the attribute `PLACED_BY_EXCEPTION`. Its `conditions`
  say who, why and when.
- **An incomplete exception refuses the whole plan**, before anything is placed. So does an exception
  without a signer, or next to `evidence` or `remediate`.
- **The exception holds for the source digest.** A copy and an additive rebuild are placed under it,
  as they would inherit a verdict. An image that staging would hold is withheld (`exception-staged`).
- **`knock verify --require exception`** reads it back.

Other predicates were set aside:

- **SLSA VSA** has no field for a person. `PASSED` would claim a verdict nobody gave. `FAILED` belongs
  to a judgment, not to the decision to go past it.
- **in-toto SVR** lists only the properties an image passed, and names a verifier, not a person.
- **A knock predicate** would be one more schema to learn.

## Consequences

- A cluster that requires a verdict refuses the image. Letting it run is a second decision, taken at
  the cluster.
- knock records the person the plan names. It does not check who they are: the approval of the plan
  is the orchestrator's.
- The name and the rationale are signed on the image. Whoever can pull it reads them, and a public
  transparency log keeps them for good.
- `knock audit` does not tell an exception apart: it reads no signed content.
- An image whose transform alters behavior cannot be placed by exception.

Full change: [openspec/changes/place-by-exception](../../../openspec/changes/place-by-exception/proposal.md).
