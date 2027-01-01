---
summary: >-
  knock verify and the Kyverno example refuse a verdict whose resourceUri names another repository than
  the one read. A reader declares the replicas it reads.
---

# Proposal

Issue served: SNCFdevelopers/knock#439.

## Why

- A verdict binds a digest. An admitted image copied over another one, signatures included, passed
  `knock verify` and the Kyverno example.

## What Changes

- **BREAKING** `verdict` and `scan-threshold` fail when the verdict that wins names another repository,
  or none. The message shows both names.
- `KNOCK_VERIFY_REMAP_IDENTITY` declares the replicas a reader reads.
- The Kyverno example makes the same comparison.

## Not in this change

- The tag: a tag moved inside one repository still passes.
- What `knock sign-verdicts` does on a verdict that names another repository.

## Impact

- Code: `domain/verify.py`, `domain/verdict.py`, `use_cases/verify.py`, `cli/verify.py`, `config.py`.
- Docs: ADR 0078, the verify guide, the Kyverno example, the threat model.
