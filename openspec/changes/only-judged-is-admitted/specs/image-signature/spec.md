## ADDED Requirements

### Requirement: an admission needs the gate

`knock reconcile` SHALL refuse a policy with `admit: true` when neither `--plan-out` nor
`--apply-plan` is given, with a `ConfigError` (exit 3), before anything is placed and on a dry run
too. The attestation backfill SHALL attest without signing.

#### Scenario: A plain reconcile of an admitting policy is refused

- **WHEN** an `admit: true` policy is reconciled without `--plan-out` or `--apply-plan`
- **THEN** the run exits 3, and nothing is placed, attested or signed

### Requirement: A registry policy declares admission explicitly

The `MirrorPolicy` schema SHALL carry a boolean `spec.admit`, defaulting to `false`. `admit: true`
SHALL mean that the policy admits what it places: each image is judged, accepted, placed and
signed. The system SHALL refuse `admit: true` on a git source, because nothing judges what it
places.

#### Scenario: Default is not admitted

- **WHEN** a policy omits `admit`
- **THEN** knock places and attests its images and signs none of them

#### Scenario: Git source refuses admit

- **WHEN** a policy with a git source declares `admit: true`
- **THEN** the policy fails validation

#### Scenario: Registry source accepts admit

- **WHEN** a policy with a registry source declares `admit: true`
- **THEN** the policy parses and validates

### Requirement: An additive rebuild inherits its source's verdict

A copy, or a rebuild whose transform only adds to the image, SHALL be admitted on the verdict of its
source digest. An image whose transform alters behavior, or that was remediated, SHALL be judged by
its own digest before it is placed.

#### Scenario: An additive rebuild is signed without a second judgment

- **WHEN** an approved operation of an `admit: true` policy rebuilds an image with a transform that
  only adds to it, and its report names the source digest
- **THEN** knock places and signs the rebuilt digest without a second judgment

#### Scenario: An altered image is judged by its own digest

- **WHEN** an operation is remediated, or its transform alters behavior
- **THEN** knock holds the built image in staging unsigned, and `promote` places it only with a
  report on its own digest

## REMOVED Requirements

### Requirement: A policy declares admission explicitly, whatever its source

**Reason**: a git source refuses `admit`, because nothing judges what it places (ADR 0072).

**Migration**: remove `admit: true` from git-sourced policies.
