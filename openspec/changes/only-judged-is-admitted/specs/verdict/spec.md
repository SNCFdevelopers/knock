## ADDED Requirements

### Requirement: a severity threshold is not a verdict

`knock verify --require verdict` SHALL read only the verified VSAs whose `inputAttestations` name a
regis report. `--require scan-threshold` SHALL read only those whose policy is the `--fail-on`
threshold. Each SHALL pass only when the newest VSA of its kind says `PASSED` and is no older than
`--max-age`.

#### Scenario: A passed scan does not stand in for a verdict

- **WHEN** a digest carries only the `PASSED` VSA of `knock attach --fail-on`
- **THEN** `--require verdict` exits 1 and `--require scan-threshold` exits 0

#### Scenario: A newer scan does not hide a failed verdict

- **WHEN** a digest carries a `FAILED` verdict and a newer `PASSED` scan threshold
- **THEN** `--require verdict` exits 1
