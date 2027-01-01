---
summary: >-
  A reader refuses an image whose last verdict is dated in the future, and knock signs none.
---

# Proposal

Issue served: SNCFdevelopers/knock#438.

## Why

- The holder of a trusted key could sign a `PASSED` dated 2126 on an admitted image. It won over every
  later `FAILED` and never got too old. `knock verify` and the Kyverno example both accepted it.

## What Changes

- `knock verify` refuses a `verdict` or a `scan-threshold` whose `timestamp` or `timeVerified` is more
  than 5 minutes ahead of its clock.
- The Kyverno example refuses the same, and a verdict with a field knock does not write: Kyverno orders
  by several fields.
- `reconcile --apply-plan`, `promote` and `sign-verdicts` refuse a report dated in the future, with the
  reason `report-future-dated`.

## Impact

- Code: `domain/verdict.py`, `domain/verify.py`, `domain/admission.py`, and the three use cases that sign.
- Docs: ADR 0075, attestations, the threat model, the re-judgment and gate guides, the Kyverno example, the schemas.
