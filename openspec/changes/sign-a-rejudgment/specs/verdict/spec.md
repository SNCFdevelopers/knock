## ADDED Requirements

### Requirement: knock signs the verdict of a re-judgment

`knock sign-verdicts` SHALL sign, for each entry of a `Rejudgments` document, a VSA on the placed
digest with the given result, `PASSED` or `FAILED`, and name the regis report in
`inputAttestations`. It SHALL NOT copy, tag or stamp anything, nor sign the image. One entry SHALL
NOT stop the others.

#### Scenario: A refusal is signed on a placed image

- **WHEN** an entry says `FAILED` on a report about the placed digest
- **THEN** the digest carries a `FAILED` VSA, and its tag and image signature are unchanged

#### Scenario: The report is about the source

- **WHEN** the report judged the source of a copy, and the copy's signed lineage names that source
- **THEN** the verdict is signed

#### Scenario: The report is about another image

- **WHEN** the report judged a digest that is neither the placed one nor a source it inherits from
- **THEN** nothing is signed, the entry is `refused` and the command exits 1

#### Scenario: The image is gone

- **WHEN** the registry does not hold the digest
- **THEN** the entry is `absent`, the other entries are signed and the command exits 0

#### Scenario: The same entry is sent again

- **WHEN** the last verdict already gives this result on this report
- **THEN** nothing is signed and the entry is `unchanged`

### Requirement: a reader trusts a set of verdict signers

`knock verify --require verdict` SHALL read the verdicts signed by `KNOCK_ATTEST_SIGNER` and by each
signer of `KNOCK_ATTEST_VERDICT_SIGNERS`. That list SHALL NOT count for `--require image-signature`.

#### Scenario: A signer cannot be read

- **WHEN** the key of one configured signer is missing
- **THEN** `knock verify --require verdict` exits 2

## MODIFIED Requirements

### Requirement: knock verify reads the newest verdict

`knock verify --require verdict` SHALL read the signature-verified VSAs on the digest, take the last
one signed by its `timestamp`, and pass only when it says `PASSED` and its `timeVerified` is no older
than `--max-age`. A VSA without `timestamp` SHALL be ordered by its `timeVerified`. On a tie,
`FAILED` SHALL win. No verdict, or none that verifies, SHALL fail.

#### Scenario: A playbook is replayed on the same report

- **WHEN** a digest carries a `PASSED` verdict and a `FAILED` one signed later, with the same
  `timeVerified`
- **THEN** `knock verify --require verdict` exits 1

#### Scenario: A replayed verdict keeps its age

- **WHEN** the last verdict signed rests on findings older than `--max-age`
- **THEN** `knock verify --require verdict` exits 1
