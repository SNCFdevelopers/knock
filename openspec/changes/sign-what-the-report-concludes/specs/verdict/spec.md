## ADDED Requirements

### Requirement: a verdict says what its report concludes

knock SHALL sign `PASSED` only on a report whose `playbooks[0].conclusion` is `accepted`, and `FAILED`
only on one where it is `refused`. It SHALL NOT derive a conclusion from the tier, the score or the
rules.

#### Scenario: The result contradicts the report

- **WHEN** an entry of `knock sign-verdicts` says `PASSED` on a report that concludes `refused`, or
  `FAILED` on one that concludes `accepted`
- **THEN** nothing is signed, the entry is `refused` with the reason `conclusion-mismatch`, and the
  command exits 1

#### Scenario: The report does not conclude

- **WHEN** the report is `inconclusive` or carries no conclusion
- **THEN** neither `PASSED` nor `FAILED` is signed, with the reason `conclusion-mismatch`

#### Scenario: The report of the source

- **WHEN** the image inherits the verdict of its source and the entry hands the report of that source
- **THEN** the conclusion of that report is the one checked
