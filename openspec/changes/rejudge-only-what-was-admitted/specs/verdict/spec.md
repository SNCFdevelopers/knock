## ADDED Requirements

### Requirement: a re-judgment never replaces an admission

`knock sign-verdicts` SHALL sign `PASSED` only on an image that carries a verified image signature of
the admission signer: `KNOCK_ATTEST_ADMISSION_SIGNER`, else `KNOCK_ATTEST_SIGNER`. A signer of
`KNOCK_ATTEST_VERDICT_SIGNERS` SHALL NOT count. `FAILED` SHALL need no image signature.

#### Scenario: The image was never admitted

- **WHEN** an entry says `PASSED` on an image without the admission signature
- **THEN** nothing is signed, the entry is `refused` with the reason `not-admitted`, and the command
  exits 1

#### Scenario: The orchestrator signed the image itself

- **WHEN** the only image signature is by the key that signs re-judgments, and the admission signer is
  another one
- **THEN** a `PASSED` is refused with the reason `not-admitted`

#### Scenario: An image placed by exception

- **WHEN** an entry says `FAILED` on an image placed by exception
- **THEN** the verdict is signed

#### Scenario: The admission key cannot be read

- **WHEN** the key of the admission signer is missing
- **THEN** the entry is `failed`, not `refused`, and the command exits 2

### Requirement: the report of a re-judgment travels with the image

`knock sign-verdicts` SHALL attest the report on the placed digest before the verdict. The verdict
SHALL cite it by the digest of the attested predicate. A report that a trusted signer already attested
on the image SHALL NOT be attested again.

#### Scenario: The run stopped between the report and the verdict

- **WHEN** the entry is sent again
- **THEN** only the verdict is signed
