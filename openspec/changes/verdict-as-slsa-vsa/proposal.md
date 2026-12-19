---
summary: >-
  knock writes the admission verdict as a SLSA Verification Summary Attestation, citing the
  regis report and its playbook. knock attach --fail-on writes one too, replacing scan/v1, and
  knock verify --require verdict reads the newest by timeVerified.
---

# Proposal

Issue served: SNCFdevelopers/knock#389.

## Why

- A reader that requires "this digest passed this policy" (Kyverno, a deployment tool, an
  auditor) had to learn knock's `scan/v1` schema. SLSA defines that statement: the VSA.
- The report attested at admission (#376) says what was seen. The verdict says what was decided,
  against which playbook. A re-judgment writes a new verdict, not a new report.

## What Changes

- Admission (`reconcile --apply-plan`, `promote`, `admit: true`) signs a `PASSED` VSA after the
  report and before the image signature. Its policy is the report's `playbook.source` URI and
  digest, else its `ruleset_hash`. Its input is the report. `timeVerified` is the report's
  `request.timestamp`.
- A report that names no playbook is withheld as `report-mismatch`, or refused by `promote`.
- `knock attach --fail-on <severity>` signs a VSA whose policy is the threshold and whose result
  is `PASSED` or `FAILED`. Without `--fail-on`, nothing is signed.
- **BREAKING** for `main` only, never released: `scan/v1` is gone; `knock verify --require
  scan-pass --max-severity` becomes `--require verdict`; the attestor port loses `verify`.

## Not in this change

- Re-judgment: uske signs its own VSA with its own key (design decision, 2026-12-19).
- An expiry field: the reader applies `--max-age` to `timeVerified` (decided on #389).

## Impact

- Code: `domain/verdict.py`, `domain/verify.py`, the attestor port, adapter and fake, `attach`,
  `verify`, the registry reconcile, `promote`.
- Docs: explanation, how-tos, Kyverno example, schema, ADR 0071, the architecture model.
- uske's kind bench must read the VSA where it read `scan/v1`.
