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

## REMOVED Requirements

### Requirement: A policy declares admission explicitly, whatever its source

**Reason**: a git source refuses `admit`, because nothing judges what it places (ADR 0072).

**Migration**: remove `admit: true` from git-sourced policies.
