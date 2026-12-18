# image-signature Specification

## Purpose
Admission signing for an image knock places — when the signature is placed relative to the
attestations, what `knock verify --require image-signature` accepts, and why a signature is never
removed from a version in service. The git-sourced counterpart is `artifact-signature`.

## Requirements

### Requirement: knock signs the image of an admitted placement

When the policy is `admit: true`, the system SHALL sign the placed image (`cosign sign`) on the copy
and rebuild paths. It SHALL sign the stamped output digest, using the configured `KNOCK_ATTEST_*`
signer and signing-config, only after the SBOM and provenance attestations succeed. A signing
failure SHALL fail the operation. When the attestation backfill runs on an `admit: true` policy, the
system SHALL sign the image in the same operation.

An image of an `admit: true` policy SHALL NOT stay under its destination tag without its signature.
When an operation fails after it moved the destination tag (stamp, SBOM, attestation or signature),
the system SHALL withdraw the tag: remove it when it did not exist before the run, or put it back on
the digest it named. The failed operation SHALL carry the reason `withdrawn`, and no alias SHALL
move onto a withdrawn tag. A staged operation is not withdrawn: its destination tag never moved.

#### Scenario: Admitted copy is signed after it is attested

- **WHEN** an `admit: true` policy imports a new tag
- **THEN** the attestor attests the output digest, then signs that same digest

#### Scenario: Non-admitted placement is attested but not signed

- **WHEN** an `admit: false` policy imports a new tag
- **THEN** the output digest is attested and never signed

#### Scenario: Attestation failure leaves the image unsigned

- **WHEN** attesting the output digest fails
- **THEN** the operation fails and no signature is placed

#### Scenario: A failure after the copy withdraws a new admitted tag

- **WHEN** an `admit: true` policy imports a new tag and the SBOM, the attestation or the signature
  fails
- **THEN** the tag is removed, the operation fails with the reason `withdrawn`, and the next
  reconcile plans the import again

#### Scenario: A failure after an update puts the tag back

- **WHEN** an `admit: true` policy updates a tag and the signature fails
- **THEN** the tag names again the digest it named before the run

#### Scenario: A failed withdrawal is reported

- **WHEN** withdrawing the tag fails too
- **THEN** the operation's error names both failures and carries no `withdrawn` reason

#### Scenario: Admit without a signer is refused

- **WHEN** a policy is `admit: true` and no `KNOCK_ATTEST_SIGNER` is configured
- **THEN** planning fails with a `ConfigError` (exit 3) before anything is placed

### Requirement: A signature is never removed from a version in service

The system SHALL NOT delete an image signature. Setting a policy from `admit: true` to `false`
SHALL stop new signatures without removing existing ones. `gc`, `purge` and reconcile deletions
SHALL touch only the referrer types they own (scan results and pending-deletion marks).

#### Scenario: Revoking admit removes nothing

- **WHEN** a policy that previously signed its images is reconciled with `admit: false`
- **THEN** no referrer is deleted and no signature call is made

### Requirement: knock verify can require the image signature

`knock verify --require image-signature` SHALL pass only when `cosign verify` returns at least one
verified claim whose `critical.type` is `https://sigstore.dev/cosign/sign/v1`. An attestation-only
digest SHALL fail, even though a bare `cosign verify` accepts it. A missing or unverifiable
signature, or unparseable output, SHALL be a gate verdict (exit 1). Failure to run cosign SHALL
exit 2. Requiring `image-signature` without a configured signer SHALL exit 3.

#### Scenario: Signed image passes

- **WHEN** the digest carries a knock image signature verifiable with the configured signer
- **THEN** `image-signature` passes

#### Scenario: Attested-only image fails

- **WHEN** the digest carries knock attestations but no image signature
- **THEN** `image-signature` fails with exit 1

### Requirement: A policy declares admission explicitly, whatever its source

The `MirrorPolicy` schema SHALL carry a boolean `spec.admit`, defaulting to `false`. `admit: true`
SHALL mean that every artifact this policy places is admitted. The system SHALL NOT refuse `admit`
on the grounds of the policy's source class. What knock signs on the git path, and in what order,
is specified by `artifact-signature`.

#### Scenario: Default is not admitted

- **WHEN** a policy omits `admit`
- **THEN** knock places and attests its images and signs none of them

#### Scenario: Git source accepts admit

- **WHEN** a policy with a git source declares `admit: true`
- **THEN** the policy parses and validates

#### Scenario: Registry source accepts admit

- **WHEN** a policy with a registry source declares `admit: true`
- **THEN** the policy parses and validates
