## ADDED Requirements

### Requirement: verify requires the admission together with the verdict

`knock verify` without `--require` SHALL pass only when `image-signature` and `verdict` both pass. The
signers of `KNOCK_ATTEST_VERDICT_SIGNERS` SHALL count for the verdict and never for the image
signature. `--require` SHALL replace the two checks with the ones it names.

#### Scenario: Never admitted, accepted by the orchestrator

- **WHEN** the digest carries a `PASSED` verdict from the orchestrator's key and no image signature
- **THEN** `knock verify` exits 1, and `knock verify --require verdict` exits 0

#### Scenario: Admitted, then refused

- **WHEN** the digest carries the image signature and its last verdict says `FAILED`
- **THEN** `knock verify` exits 1

#### Scenario: Admitted and still accepted

- **WHEN** the digest carries the image signature and its last verdict says `PASSED`
- **THEN** `knock verify` exits 0
