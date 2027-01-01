## ADDED Requirements

### Requirement: a verdict dated in the future is refused

A reader SHALL refuse an image when the last verdict signed on it has a `timestamp` or a `timeVerified`
more than 5 minutes ahead of the reader's clock. It SHALL NOT fall back on an earlier verdict. The same
holds for a scan threshold.

#### Scenario: A PASSED dated in the future hides a FAILED

- **WHEN** a `PASSED` has a `timestamp` in 2126 and a `FAILED` is signed after it
- **THEN** the check fails and says that the verdict is dated in the future

#### Scenario: Clocks that disagree

- **WHEN** the last verdict is dated 5 minutes ahead or less
- **THEN** its date is no reason to refuse it

### Requirement: knock signs no verdict on a report dated in the future

knock SHALL refuse a report whose `request.timestamp` is more than 5 minutes ahead of its clock, with
the reason `report-future-dated`, before anything is copied or signed.

#### Scenario: The report of an admission or a re-judgment

- **WHEN** `reconcile --apply-plan`, `promote` or `sign-verdicts` reads such a report
- **THEN** the operation is withheld or refused, and nothing is signed
