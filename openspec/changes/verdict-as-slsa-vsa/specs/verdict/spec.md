## ADDED Requirements

### Requirement: knock verify reads the newest verdict

`knock verify --require verdict` SHALL read the signature-verified VSAs on the digest, take the
one with the newest `timeVerified`, and pass only when it says `PASSED` and is no older than
`--max-age`. No verdict, or none that verifies, SHALL fail.

#### Scenario: A re-judgment overrides an earlier verdict

- **WHEN** a digest carries a `PASSED` verdict and a newer `FAILED` one
- **THEN** `knock verify --require verdict` exits 1

#### Scenario: A stale verdict fails

- **WHEN** the newest verdict is older than `--max-age`
- **THEN** `knock verify --require verdict` exits 1

### Requirement: knock attach judges a scan only against a threshold

With a signer, `knock attach --fail-on <severity>` SHALL sign a VSA whose policy is the threshold,
whose input is the attached report referrer, and whose result is `FAILED` when the scan has a
finding at or above the threshold, else `PASSED`. Without `--fail-on`, knock SHALL sign nothing.

#### Scenario: A breached threshold is signed FAILED

- **WHEN** `knock attach --fail-on high` ingests a scan with a critical finding
- **THEN** the signed VSA says `FAILED` and the command exits 1
