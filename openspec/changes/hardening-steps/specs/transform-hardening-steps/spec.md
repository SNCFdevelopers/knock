# Spec Delta

## Purpose

Transform steps that harden a rebuilt image without changing what it runs: clearing setuid and setgid bits, declaring a healthcheck, and declaring descriptive labels.

## ADDED Requirements

### Requirement: dropSetuid clears setuid and setgid bits

The transform step `dropSetuid` SHALL take no parameters. It SHALL clear the setuid and setgid bits
on every regular file of the image's root filesystem, without crossing into other mounted filesystems,
and SHALL change no other permission bit. Policy validation SHALL refuse any parameter.

#### Scenario: Setuid binaries lose the bit

- **WHEN** a source image has `/usr/bin/passwd` and `/bin/su` with mode `4755` and the import lists `dropSetuid`
- **THEN** the rebuilt image has both files with mode `0755`, and every other file keeps its mode

#### Scenario: Parameters refused

- **WHEN** a policy declares `dropSetuid: {paths: ["/usr/bin"]}`
- **THEN** policy validation fails with a `PolicyValidationError` naming the step, and nothing is planned

### Requirement: setHealthcheck declares an exec-form healthcheck

The transform step `setHealthcheck` SHALL take `command` (a non-empty list of strings) and optional
`interval`, `timeout` (durations such as `30s` or `1m`) and `retries` (a positive integer). It SHALL
change only the image config, never the filesystem, so the rebuilt image's config SHALL declare a
healthcheck that runs `command` in exec form, with no shell, and with the given settings. A
`command` element containing a newline, or a duration outside the pattern, SHALL be refused at
validation.

#### Scenario: Healthcheck declared

- **WHEN** the import lists `setHealthcheck: {command: ["redis-cli", "ping"], interval: "30s", retries: 3}`
- **THEN** the rebuilt image's config declares a healthcheck testing `["CMD", "redis-cli", "ping"]` with interval 30s and 3 retries, and no layer is added for it

#### Scenario: Newline in the command refused

- **WHEN** a `command` element contains `"\n"`
- **THEN** policy validation fails with a `PolicyValidationError`

### Requirement: setLabels declares config labels, except stamped keys

The transform step `setLabels` SHALL take `labels`, a non-empty map from label key to string value,
and SHALL declare each pair as a label of the rebuilt image's config. Keys SHALL match the OCI
annotation key grammar. Policy validation SHALL refuse the keys knock stamps
(`org.opencontainers.image.source`, `.revision`, `.base.name`, `.base.digest`, `.created`), since a
policy must not contradict the provenance knock records.

#### Scenario: Descriptive labels declared

- **WHEN** the import lists `setLabels: {labels: {"org.opencontainers.image.title": "redis", "org.opencontainers.image.licenses": "BSD-3-Clause"}}`
- **THEN** the rebuilt image's config carries both labels with those values

#### Scenario: Stamped key refused

- **WHEN** `labels` contains `org.opencontainers.image.revision`
- **THEN** policy validation fails with a `PolicyValidationError` naming the key

### Requirement: Hardening steps are not behavior-altering

`dropSetuid`, `setHealthcheck` and `setLabels` SHALL NOT be behavior-altering steps. An import that
lists only these steps, with or without the existing steps, SHALL require neither a probe nor a
staging registry.

#### Scenario: No guard required

- **WHEN** an import lists `rewritePackageSources`, `upgradePackages`, `dropSetuid` and `setLabels`, without `probe`
- **THEN** the policy validates and `reconcile --apply-plan` without `--stage-to` applies its rebuilds
