# coverage-report Specification

## ADDED Requirements

### Requirement: An audit can be split into shards

`knock audit` SHALL accept `--shard-index` (0-based) and `--shard-count`, and audit only the
repositories that shard owns. Ownership SHALL depend only on the repository's full name and the
shard count. An index not lower than the count, or a count above 1 without an index, SHALL be refused
before any registry call. The text summary SHALL name the shard.

#### Scenario: Shards cover the registry exactly once

- **WHEN** an unchanged registry is audited by every shard of the same `--shard-count`
- **THEN** each repository is audited by exactly one shard

#### Scenario: Overlapping registry entries

- **WHEN** two configured entries cover the same repository
- **THEN** its images appear once in the report

#### Scenario: Shard identified in the report

- **WHEN** `knock audit --shard-index 3 --shard-count 20` writes its JSON report
- **THEN** `shard` is `{"index": 3, "count": 20}`

#### Scenario: Forgotten index

- **WHEN** `knock audit --shard-count 20` runs without `--shard-index`
- **THEN** it is refused, instead of auditing shard 0 in every job

#### Scenario: Unsharded run

- **WHEN** `knock audit` runs without shard options
- **THEN** every repository is audited and `shard` is `null`

### Requirement: Parallel reads do not change the report

`knock audit` SHALL accept `--concurrency`, defaulting to `KNOCK_MAX_CONCURRENCY`. The report SHALL
be the same, in the same order, whatever the concurrency.

#### Scenario: Same report at two concurrencies

- **WHEN** an unchanged registry is audited with `--concurrency 1`, then with `--concurrency 8`
- **THEN** the two JSON reports are identical

### Requirement: An unreadable repository is reported and fails the audit

When listing a repository's tags fails, `knock audit` SHALL record it in `repository_errors` with
its `repository` and `error`, count it in `counts.repositories_errored`, and audit the remaining
repositories. The exit code SHALL be non-zero, with or without a `--fail-on` option.

#### Scenario: One repository cannot be listed

- **WHEN** listing the tags of one repository out of three fails
- **THEN** the report holds the outcomes of the other two and one entry in `repository_errors`
- **AND** the exit code is non-zero

### Requirement: Repositories without images are counted

`counts.repositories` SHALL give the number of repositories read, and
`counts.repositories_without_images` how many of them yielded no image, including those the registry
says it does not know. These counts alone SHALL NOT change the exit code.

#### Scenario: Repository in the catalog but unknown to the tag listing

- **WHEN** the catalog names a repository and listing its tags answers `NAME_UNKNOWN`
- **THEN** `counts.repositories_without_images` includes it

### Requirement: An unreadable image is an error on that image only

An image whose digest or annotations cannot be read SHALL be reported as an error on that image. The
other images SHALL be audited and the report written. Fields of the manifest that the audit does not
use SHALL NOT affect it. Invalid text in an annotation is replaced, not refused.

#### Scenario: Annotation that is not a string

- **WHEN** one image carries a number as an annotation value
- **THEN** its outcome carries an error, the others are audited, and the exit code is non-zero

#### Scenario: Image format without annotations

- **WHEN** the registry holds a Docker schema 1 image
- **THEN** it is reported as uncovered, without an error

### Requirement: A transient failure is retried once

`knock audit` SHALL retry each failed image, repository or catalog read once, and report an error
only when the second attempt fails. A catalog is retried from its first page.

#### Scenario: Registry briefly unavailable

- **WHEN** reading one image fails, then succeeds on the second attempt
- **THEN** its outcome carries no error and the exit code is not affected

#### Scenario: Catalog briefly unavailable

- **WHEN** one page of the catalog fails, then the whole catalog is read on the second attempt
- **THEN** the audit runs as if nothing had failed

### Requirement: A gate does not pass on missing evidence

With `--fail-on-uncovered` or `--fail-on-unsigned`, `knock audit` SHALL exit non-zero when an
audited registry entry yields no repository before sharding, when no registry is configured, or when
an unsharded audit finds no image, and SHALL refuse `--limit` as a configuration error. Without a gate, both keep their current behaviour. A shard that owns no
repository of a non-empty registry SHALL pass.

#### Scenario: Account that sees nothing

- **WHEN** the catalog answers with an empty list and `--fail-on-uncovered` is set
- **THEN** the exit code is non-zero and the error names the registry entry

#### Scenario: Gate on a sample

- **WHEN** `knock audit --limit 100 --fail-on-uncovered` runs
- **THEN** it is refused before any registry call

#### Scenario: Shard with nothing to do

- **WHEN** a registry holds three repositories and one of twenty shards owns none
- **THEN** that shard exits 0

#### Scenario: Whole registry without images

- **WHEN** an unsharded audit with `--fail-on-uncovered` reads repositories but finds no image
- **THEN** the exit code is non-zero

#### Scenario: No registry configured

- **WHEN** no registry is configured and `--fail-on-uncovered` is set
- **THEN** the command is refused as a configuration error

### Requirement: Every fact in an outcome describes one digest

The stamp, `signed` and `sbom` of an outcome SHALL be read from the manifest named by its `digest`.

#### Scenario: Tag moves during the audit

- **WHEN** a tag is moved between the stamp read and the signature probe
- **THEN** the outcome describes only the first image

### Requirement: Progress stays out of the report

`knock audit` SHALL report progress on stderr every 1,000 images. In JSON mode, stdout SHALL hold
only the report.

#### Scenario: JSON output stays parseable

- **WHEN** an audit of 2,500 images runs with `KNOCK_LOG_FORMAT=json`
- **THEN** progress appears on stderr and stdout parses as one JSON document
