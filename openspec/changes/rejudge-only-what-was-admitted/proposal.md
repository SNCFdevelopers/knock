---
summary: >-
  knock sign-verdicts signs PASSED only on an image that carries the admission signature, and attests
  the report of each re-judgment on the image.
---

# Proposal

Issue served: SNCFdevelopers/knock#428.

## Why

- `knock sign-verdicts` signed `PASSED` on any placed digest. The last verdict wins, so the key of
  the orchestrator could accept an image that knock never admitted.
- The report of a re-judgment was cited and not attested: what justified the change stayed with the
  orchestrator.

## What Changes

- `PASSED` needs the admission signature. Otherwise the entry is `refused`, with the reason
  `not-admitted`. `FAILED` needs none.
- New setting `KNOCK_ATTEST_ADMISSION_SIGNER`: who signs the images, when it is not
  `KNOCK_ATTEST_SIGNER`. The image signature is then checked against it alone.
- The report is attested before the verdict, once.
- `SignedVerdicts` entries carry a `reason` when they are refused.
- An image signature that cannot be read is an error, no longer an absence.
- The digest of a report is also the digest of its attested predicate, whatever numbers it holds.

## Not in this change

- What readers ask for by default: SNCFdevelopers/knock#429.
- The result checked against the report: SNCFdevelopers/knock#427.

## Impact

- Code: `use_cases/sign_verdicts.py`, `domain/rejudgment.py`, `domain/verdict.py`, `config.py`, the
  attestor port and adapter.
- Docs: ADR 0075, attestations, the re-judgment guide, the glossary, the schemas, the model.
- An orchestrator with its own key must set `KNOCK_ATTEST_ADMISSION_SIGNER`.
