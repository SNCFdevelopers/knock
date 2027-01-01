---
summary: >-
  knock sign-verdicts signs the verdict of a re-judgment on images already placed, PASSED or
  FAILED. The last verdict signed wins at every reader, and readers trust a set of signers.
---

# Proposal

Issue served: SNCFdevelopers/knock#420.

## Why

- ADR 0071 expects a re-judgment to write a new VSA on the placed digest. No command does it, and
  knock only ever signs `PASSED`.
- A playbook replayed on the report of the admission gives the same `timeVerified`. "The newest"
  does not tell the two verdicts apart.

## What Changes

- New command `knock sign-verdicts --rejudgments FILE --out FILE`, with two published documents,
  `Rejudgments` and `SignedVerdicts`.
- Every VSA knock writes carries `timestamp`, the time of the signature. `knock verify` orders by it.
- New setting `KNOCK_ATTEST_VERDICT_SIGNERS`: signers trusted next to `KNOCK_ATTEST_SIGNER` for
  verdicts and lineage.
- `knock verify` exits 2, not 1, when cosign cannot read the attestations.
- A `FAILED` VSA says `FAILED` in `verifiedLevels`, as SLSA asks, and claims no tier.
- The Kyverno example becomes an `ImageValidatingPolicy`, for Kyverno 1.20 or later.

## Not in this change

- Finding which images to judge again, and replaying the playbook: uske (SNCFdevelopers/uske#176).
- Removing an image whose last verdict is `FAILED`.

## Impact

- Code: `domain/rejudgment.py`, `use_cases/sign_verdicts.py`, `domain/verdict.py`, `domain/verify.py`,
  `domain/admission.py`, the attestor port, adapter and fake, `config.py`.
- Docs: ADR 0075, explanation, how-to, glossary, Kyverno example, schemas, the architecture model.
