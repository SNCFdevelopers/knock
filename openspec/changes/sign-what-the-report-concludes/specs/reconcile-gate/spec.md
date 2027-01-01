## ADDED Requirements

### Requirement: only an accepting report admits

With `admit: true`, `reconcile --apply-plan` and `promote` SHALL place and sign an image only on a
report that concludes `accepted`. Any other report SHALL be reported with the reason
`conclusion-mismatch`, before anything is copied.

#### Scenario: The report refuses the image

- **WHEN** an approved operation hands a report that concludes `refused` or `inconclusive`, or that
  carries no conclusion
- **THEN** the operation is `withheld`, and nothing is copied, attested or signed

#### Scenario: The report of a staged image refuses it

- **WHEN** a staged entry hands such a report to `promote`
- **THEN** the entry fails before any copy

#### Scenario: A repair is ordered on a refused source

- **WHEN** an approved operation carries `remediate` and the report of its source concludes `refused`
- **THEN** the repaired image is built and held in staging, and is not signed
