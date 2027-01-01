## ADDED Requirements

### Requirement: an approved operation can be placed by exception

An operation of the `--apply-plan` file MAY carry `exception` with `by`, `why` and `at`. knock SHALL
place and stamp its image, attach its SBOM and sign the exception on the placed digest, before the
tag. It SHALL sign neither the image nor a verdict, whatever `admit` says.

#### Scenario: An exception under an admitting policy

- **WHEN** an approved operation of an `admit: true` policy carries an exception and no report
- **THEN** the image is placed and stamped, its digest carries the signed exception, and it has no
  image signature and no verdict

#### Scenario: The upstream moved since the decision

- **WHEN** the operation names digest A and the live source digest is now B
- **THEN** the operation is withheld

#### Scenario: The image would be held in staging

- **WHEN** the operation's transform alters behavior
- **THEN** it is withheld with the reason `exception-staged`

### Requirement: an incomplete exception is refused before anything is placed

knock SHALL refuse the plan with a `ConfigError` (exit 3) when an exception lacks a non-empty `by`
or `why`, or an `at` with a time zone. It SHALL do the same when the operation also carries
`evidence` or `remediate`, or when no signer is configured.

#### Scenario: No rationale

- **WHEN** one operation of the plan carries an exception without `why`
- **THEN** the run exits 3, and no operation of the plan is placed
