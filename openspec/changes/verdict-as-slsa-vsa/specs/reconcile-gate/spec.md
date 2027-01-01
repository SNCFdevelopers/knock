## ADDED Requirements

### Requirement: an admission signs its verdict as a SLSA VSA

When knock places an image under an admitting policy with its report (`evidence.report`), it
SHALL sign, after the report and before the image signature, an in-toto statement of predicate
type `https://slsa.dev/verification_summary/v1` on the placed digest. Its `verificationResult`
SHALL be `PASSED`, its `policy` SHALL name the playbook the report applied, and its
`inputAttestations` SHALL name the report. knock SHALL withhold (or `promote` refuse) an entry
whose report names no playbook, or was judged on more than one: a VSA names a single policy.

#### Scenario: An admitted image carries report, verdict, signature

- **WHEN** an approved entry of an admitting policy names a report that judged its digest
- **THEN** the placed digest carries the signed report, then a `PASSED` VSA whose `resourceUri`
  is `oci://<destination>@<digest>`, then the image signature

#### Scenario: A report without its playbook is withheld

- **WHEN** the named report has neither `playbook.source` nor `playbook.ruleset_hash`
- **THEN** the operation is reported `withheld` with reason `report-mismatch`

#### Scenario: A report judged on several playbooks is withheld

- **WHEN** the `playbooks` of the named report hold more than one entry
- **THEN** the operation is reported `withheld` with reason `report-mismatch`, and `promote` refuses
  such an entry before it copies anything
