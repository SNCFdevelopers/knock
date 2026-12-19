---
summary: >-
  The orchestrator hands knock, in the approved plan, the regis report each operation was judged
  on. With admit true, knock checks it judged the approved digest and signs it on the placed
  digest as regis report/v1, before the image signature.
---

# Proposal

Issue served: SNCFdevelopers/knock#376.

## Why

- A new playbook re-judges the fleet with `regis evaluate <report>`, without a new scan. That needs
  the report the admission was judged on; a new scan judges other findings.
- knock already signs at admission. The report is one more signed object on the same digest.

## What Changes

- `ReconcilePlan` entries and `StagedRebuilds` entries gain `evidence.report`: a path to the
  regis report, relative to the document. Not part of the approval key.
- With `admit: true`, `reconcile --apply-plan` withholds an entry without a report
  (`report-missing`) or with one that judged another digest than `sourceDigest`
  (`report-mismatch`). `promote` refuses such an entry before copying (`stagedDigest`).
- knock signs the report as `https://regis.dev/predicate/report/v1` on the placed digest, last
  before the image signature.
- **BREAKING** for `main` only, never released: an admitting plan without reports places nothing.

## Not in this change

- The verdict as a SLSA VSA (#389).
- Reports of refused versions (quarantine).
- `knock verify --require report`.

## Impact

- Code: `domain/admission_report.py`, `domain/gate.py`, `use_cases/evidence.py`, the registry
  reconcile, `promote`, the two CLI commands.
- Docs: gate example (plan, staged file, two abridged reports), explanation, ADR 0070, schemas.
- uske, as the orchestrator of the kind bench, must hand the reports to admit.
