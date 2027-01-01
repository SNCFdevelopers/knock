---
summary: >-
  knock signs PASSED only on a report that concludes accepted, and FAILED only on one that concludes
  refused.
---

# Proposal

Issue served: SNCFdevelopers/knock#427.

## Why

- knock signed `PASSED` without reading what the report says of the image. A report on the tier
  `rejected` was signed `PASSED`, at admission and by `knock sign-verdicts`.
- A regis report now carries a conclusion (SNCFdevelopers/regis#1037), so knock can read it without
  judging.

## What Changes

- **Breaking.** With `admit: true`, `reconcile --apply-plan` and `promote` need a report that concludes
  `accepted`. Otherwise nothing is placed, with the reason `conclusion-mismatch`.
- `knock sign-verdicts` refuses a result that the report does not conclude, with the same reason.
- The operations that `promote` refuses on their report carry a `reason`.

## Not in this change

- Marking the accepting tiers of the playbooks of an orchestrator: SNCFdevelopers/uske#189.

## Impact

- Code: `domain/admission.py`, `domain/verdict.py`, `use_cases/reconcile_registry.py`,
  `use_cases/promote.py`, `use_cases/sign_verdicts.py`.
- Docs: ADR 0077, attestations, the re-judgment guide, the gate example, the glossary, the schemas.
- Needs a regis that writes `schemaVersion` 9 and a playbook that uses `accepts`.
