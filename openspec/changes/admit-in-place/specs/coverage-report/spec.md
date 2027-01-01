## ADDED Requirements

### Requirement: the audit tells an admission in place from a gap

With `--in-place`, `knock audit` SHALL report, for each image without a stamp, whether both the
admission signature and the statement `ADMITTED_IN_PLACE` verify. `--fail-on-uncovered` SHALL NOT
count such an image as a gap.

#### Scenario: An image admitted in place

- **WHEN** both verify on an image without a stamp
- **THEN** `admitted_in_place` is true, and the gate passes

#### Scenario: A signature alone

- **WHEN** only one of the two verifies
- **THEN** `admitted_in_place` is false, and the gate fails
