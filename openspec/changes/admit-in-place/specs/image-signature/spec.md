## ADDED Requirements

### Requirement: knock admits an image already in the registry

`knock admit` SHALL sign, on the digest it is given, a statement that knock did not place the image,
the regis report, a `PASSED` verdict, then the image. It SHALL NOT copy, tag or stamp anything, nor
sign a lineage.

#### Scenario: An in-house image is admitted

- **WHEN** the report judged that digest and concludes `accepted`, and the repository is declared
- **THEN** its digest and tags are unchanged, and `knock verify` accepts it by default

#### Scenario: The report does not accept this digest

- **WHEN** the report judged another digest, or does not conclude `accepted`
- **THEN** nothing is signed and the command exits 1

#### Scenario: The repository is not declared

- **WHEN** no value of `KNOCK_ADMIT_IN_PLACE` holds the repository
- **THEN** nothing is signed and the command exits 3

#### Scenario: The stamp is not backed by a lineage

- **WHEN** the image carries knock's stamp and no lineage signed by a trusted key
- **THEN** nothing is signed and the command exits 1

#### Scenario: The image is already admitted

- **WHEN** the image carries the admission signature and its last verdict cites the same report
- **THEN** nothing is signed and the command exits 0

#### Scenario: The admission was withdrawn

- **WHEN** the last verdict of an admitted image is `FAILED`
- **THEN** nothing is signed and the command exits 1
