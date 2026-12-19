## ADDED Requirements

### Requirement: an admission attests the report it was judged on

Under `reconcile --apply-plan`, for a policy with `admit: true`, knock SHALL apply an approved
operation only when its entry names, in `evidence.report`, a regis report whose `request.digest`
is the entry's source digest. Otherwise knock SHALL withhold it, with reason `report-missing` or
`report-mismatch`. When it places the image, knock SHALL sign the report on the placed digest as
an in-toto statement of predicate type `https://regis.dev/predicate/report/v1`, before it signs
the image. `promote` SHALL apply the same rule to a staged entry against its staged digest, and
SHALL refuse the entry before copying anything.

#### Scenario: An admitted import carries its report

- **WHEN** an approved entry of an admitting policy names the report that judged its source digest
- **THEN** the placed digest carries a signed `report/v1` statement whose predicate is that report,
  and then the image signature

#### Scenario: An admission without a report is withheld

- **WHEN** an approved entry of an admitting policy names no report
- **THEN** the operation is reported `withheld` with reason `report-missing`, and nothing is placed

#### Scenario: A report of another digest is withheld

- **WHEN** the named report judged another digest than the entry's source digest
- **THEN** the operation is reported `withheld` with reason `report-mismatch`

#### Scenario: A policy that does not admit needs no report

- **WHEN** an approved entry of a policy without `admit: true` names no report
- **THEN** the operation is applied and no report is attested
