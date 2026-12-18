# declarations-attestation Specification

## Purpose
How knock carries what an operator declares about an image to regis: a signed attestation, kept
up to date without placing the image again.

## Requirements

### Requirement: knock signs what a policy declares for regis

A MirrorPolicy with a registry source SHALL accept `spec.declarations.analyzers` and the same
block on each import. The two SHALL merge field by field within each analyzer, and the import
SHALL win. When a signer is configured, knock SHALL attest the result as an in-toto statement of
type `https://regis.dev/predicate/declarations/v1` on each image it places, before it signs the
image. The predicate SHALL carry `analyzers` and `attested_at`.

#### Scenario: A placed image

- **WHEN** a policy declares `endoflife.product` and knock places an image
- **THEN** the placed digest carries a declarations statement with that field, and no
  `io.regis.*` annotation from knock

#### Scenario: A git source

- **WHEN** a policy with a git source declares `declarations`
- **THEN** the policy is refused

### Requirement: knock attests again when the declarations change

For a digest it keeps, knock SHALL compare the declarations with the most recent verified
statement, and attest again when they differ, without placing the image again or signing it.
Removing every declaration SHALL attest an empty statement.

#### Scenario: Changed

- **WHEN** the statement on a kept digest declares another product
- **THEN** knock attests the new one, and reports `attested` with `declarations-changed`

#### Scenario: Unchanged

- **WHEN** the statement already declares what the policy declares
- **THEN** knock attests nothing and reports the tag `skipped`
