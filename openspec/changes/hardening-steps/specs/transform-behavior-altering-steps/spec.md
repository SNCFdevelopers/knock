# Spec Delta

## Purpose

Transform steps that change what a rebuilt image does: running it as a different user, and removing OS packages. They are marked behavior-altering, so the rebuild probe and staging guard them.

## ADDED Requirements

### Requirement: Behavior-altering steps are marked in the vocabulary

Every transform step SHALL be either behavior-altering or not, as a fixed property of the step.
`setUser` and `removePackages` SHALL be behavior-altering. `injectCA`, `rewritePackageSources`,
`setTimezone`, `upgradePackages`, `dropSetuid`, `setHealthcheck` and `setLabels` SHALL NOT be.

#### Scenario: Existing steps keep their behavior

- **WHEN** a policy that validated before this change, with no new step, is validated
- **THEN** it still validates without a `probe`, and its transform version is unchanged

### Requirement: setUser sets the rebuilt image's user

The transform step `setUser` SHALL take `user`, a plain name or `uid[:gid]` of 1 to 64 characters
per part from `[A-Za-z0-9._-]`. Validation SHALL refuse a root-equivalent value (`root`, `0`, `0:0`,
`root:root`), a value outside the pattern, more than one `setUser` in the same transform list, and a
`setUser` that is not the last step of the list. The rebuilt image's config SHALL declare `user`.
When the list contains `setUser`, the rendered Dockerfile SHALL end with `USER <user>` and SHALL NOT
also restore the source image's user. The other transform instructions SHALL still run as root.

#### Scenario: Root source rebuilt as non-root

- **WHEN** the source declares no user and the import lists `rewritePackageSources` then `setUser: {user: "65532:65532"}`
- **THEN** the rebuilt image declares user `65532:65532`

#### Scenario: setUser replaces the restored source user

- **WHEN** the source declares `User: "app"` and the import lists `upgradePackages` (after `rewritePackageSources`) then `setUser: {user: "1000"}`
- **THEN** the Dockerfile switches to `root` before the transform instructions, ends with `USER 1000`, and contains no `USER app`

#### Scenario: setUser not last refused

- **WHEN** an import lists `setUser` before `dropSetuid`
- **THEN** policy validation fails with a `PolicyValidationError` stating that `setUser` must be the last step

#### Scenario: Root-equivalent value refused

- **WHEN** an import lists `setUser: {user: "0"}`
- **THEN** policy validation fails with a `PolicyValidationError`

### Requirement: removePackages removes exactly the named OS packages

The transform step `removePackages` SHALL take `packages`, a non-empty list of package names matching
`^[a-z0-9][a-z0-9+._-]{0,127}$`. It SHALL purge them through apt (Debian, Ubuntu) or apk (Alpine). The
build SHALL fail, with a message naming the step and the offending package, when:

- a named package is not installed;
- removing the list would also remove a package that is not named (a reverse dependency);
- the image has neither apt nor apk.

The step SHALL need no package repository, so it SHALL NOT require `rewritePackageSources`.

#### Scenario: Unused packages removed

- **WHEN** a Debian source has `curl` and `wget` installed, nothing depends on them, and the import lists `removePackages: {packages: ["curl", "wget"]}`
- **THEN** the rebuilt image's package database no longer lists `curl` or `wget`, and every other package is still installed

#### Scenario: Package not installed fails the build

- **WHEN** the import lists `removePackages: {packages: ["telnet"]}` and the source has no `telnet` package
- **THEN** the build fails with a message naming `removePackages` and `telnet`, and nothing is pushed

#### Scenario: Removal that drags dependents fails the build

- **WHEN** the import lists `removePackages: {packages: ["libssl3"]}` and installed packages depend on `libssl3`
- **THEN** the build fails with a message naming `removePackages` and the packages that would be removed with it, and nothing is pushed

#### Scenario: Unsupported image fails the build

- **WHEN** the source image has neither `apt-get` nor `apk`
- **THEN** the build fails with a message naming `removePackages`, and nothing is pushed
