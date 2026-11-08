# Spec Delta

## Purpose

Guards rebuilds whose transform changes what the image does. A policy-declared probe must succeed inside the rebuilt image, and the image must go through staging, so an external evaluator judges it before any consumer can pull it.

## ADDED Requirements

### Requirement: An import with a behavior-altering step declares a probe

`Defaults` and `ImportProfile` SHALL accept an optional `probe` with one field, `command`: a
non-empty list of strings, none containing a newline. An import inherits the `probe` of the
defaults unless it declares its own. Policy validation SHALL refuse an import whose effective
transform list contains a behavior-altering step when that import has no effective `probe`. A
`probe` on an import without a behavior-altering step SHALL be accepted and run the same way.

#### Scenario: Missing probe refused

- **WHEN** an import lists `setUser: {user: "1000"}` and neither it nor the defaults declare `probe`
- **THEN** policy validation fails with a `PolicyValidationError` naming the import and the behavior-altering step

#### Scenario: Probe inherited from defaults

- **WHEN** the defaults declare `probe: {command: ["redis-server", "--version"]}` and an import lists `removePackages` without its own `probe`
- **THEN** the policy validates, and that import's rebuilds are probed with `redis-server --version`

### Requirement: The probe runs in the rebuilt image as its final user

After a rebuild pushes its image, knock SHALL run the probe `command` in exec form inside that image,
identified by digest, as the user the rebuilt image's config declares, and on every platform the
rebuild built. The probe SHALL export nothing: it SHALL add no tag, layer or referrer anywhere. The
probe's command and outcome SHALL NOT take part in the transform version.

#### Scenario: Probe passes

- **WHEN** an import lists `setUser: {user: "65532"}` with `probe: {command: ["redis-server", "--version"]}` and the binary runs as uid 65532 on `linux/amd64` and `linux/arm64`
- **THEN** the operation continues to stamping, SBOM and attestation, and the staged image is the digest that was probed

#### Scenario: Probe runs as the final user

- **WHEN** the probe command is `["id", "-u"]` and the import ends with `setUser: {user: "1000"}`
- **THEN** the probe runs with uid 1000

### Requirement: A failed probe fails the operation

When the probe exits non-zero on any platform, the operation SHALL fail. knock SHALL NOT stamp,
attest or sign the image, and SHALL NOT list it in the staged rebuilds file. The reporter SHALL
record the failure against that operation as a probe failure, and other operations SHALL continue.
The command SHALL exit non-zero at the end of the run.

#### Scenario: Removed package breaks the entrypoint

- **WHEN** an import lists `removePackages: {packages: ["bash"]}` with `probe: {command: ["/docker-entrypoint.sh", "--help"]}` and the entrypoint needs bash
- **THEN** the operation fails as a probe failure, no staged entry is written for it, and the next pass plans the same rebuild again

### Requirement: Behavior-altering rebuilds require staging

`reconcile --apply-plan` SHALL refuse the whole plan when it runs without `--stage-to` and the plan
holds a build operation whose transform list contains a behavior-altering step. The refusal SHALL
happen before any operation of the plan is applied, SHALL be a domain error (exit 1), and SHALL name
each such import and step. Applying part of a plan would leave the operator to work out what ran.

#### Scenario: No staging, nothing applied

- **WHEN** a plan holds a rebuild of an import that lists `setUser` and a copy of another import, and `reconcile --apply-plan` runs without `--stage-to`
- **THEN** the command exits 1 naming the import and `setUser`, and neither the rebuild nor the copy is applied

#### Scenario: With staging, the altering rebuild is held

- **WHEN** the same plan is applied with `--stage-to staging --staged-out staged.json` and the probe passes
- **THEN** the rebuilt image is pushed to staging, listed in `staged.json`, and not signed as admitted
