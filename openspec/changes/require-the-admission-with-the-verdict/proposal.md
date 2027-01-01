---
summary: >-
  knock verify without --require checks the image signature and the last verdict. The Kyverno example
  requires both, the image signature from the admission key only.
---

# Proposal

Issue served: SNCFdevelopers/knock#429.

## Why

- `knock verify` and the Kyverno example read only the verdict. An image that was never admitted
  passes both with a `PASSED` signed by the orchestrator's key.

## What Changes

- **BREAKING** `knock verify` without `--require` checks `image-signature` and `verdict`. It checked
  `verdict` alone.
- The Kyverno example requires the image signature, by its predicate type and from the admission key
  only, next to the last verdict from either key.

## Not in this change

- What `knock sign-verdicts` accepts to sign (SNCFdevelopers/knock#428).
- Trying the policy in a real cluster (SNCFdevelopers/uske#190).

## Impact

- Code: `domain/verify.py`, `use_cases/verify.py`, `cli/verify.py`.
- Docs: ADR 0076, the verify guide, the Kyverno example, explanation.
