---
summary: >-
  knock signs only an image that was judged and accepted. reconcile refuses an admit: true policy
  without the gate, and a git source refuses admit: a skill is placed, not admitted.
---

# Proposal

## Why

- An admitted image was judged, accepted, placed and signed. The gate already enforces it: under
  `--apply-plan` and `promote`, no report means no admission.
- A copy or a purely additive rebuild inherits its source's verdict. An image whose transform alters
  behavior, or that was remediated, is judged by its own digest in staging. This is unchanged.
- A plain `reconcile` of an `admit: true` policy signs images nobody judged. A git source does the
  same for skills. The signature then means two things.

## What Changes

- **BREAKING** `reconcile` refuses an `admit: true` policy without `--plan-out` or `--apply-plan`
  (`ConfigError`, exit 3), dry run included.
- **BREAKING** `admit: true` on a git source is a validation error.
- **BREAKING** `knock verify --require verdict` reads only a regis verdict. The VSA of `knock attach
  --fail-on` moves to `--require scan-threshold`.
- The attestation backfill attests and never signs.

## Not in this change

- Judging a skill. When a judge exists, a git source can accept `admit` again.

## Impact

- Code: `domain/mirror_policy.py`, the registry and git planners.
- Docs: ADR 0072, glossary, how-to, examples, the architecture model.
- uske is unaffected: it applies `admit: true` only through the gate.
