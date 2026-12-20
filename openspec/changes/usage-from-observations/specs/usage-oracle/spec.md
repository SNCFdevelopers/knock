## ADDED Requirements

### Requirement: knock answers the usage oracle from several sources

`knock usage answer` SHALL read one usage query on stdin and print one usage answer on stdout.
`last_seen` SHALL be the newest sighting of the queried image across every source listed in
`KNOCK_USAGE_SOURCES` since `since`, or null when no source saw it.

#### Scenario: The newest sighting wins

- **WHEN** an `otlp-file` source saw the image three days ago and a `command` source answers
  yesterday
- **THEN** `last_seen` is yesterday's timestamp

### Requirement: A sighting is read from OpenTelemetry conventions

A record in an `otlp-file` source SHALL count as an exact sighting when its resource's
`container.image.repo_digests`, `oci.manifest.digest` or `container.image.id` names the queried
index digest, one of its platform manifests or one of their configs. Its timestamp SHALL be the
sighting's time. Records whose resource fails the source's attribute filter SHALL be ignored.

#### Scenario: A platform manifest stands for its index

- **WHEN** the query names an index digest and a log record's `container.image.repo_digests`
  holds one of its platform manifests
- **THEN** that record counts

#### Scenario: A Docker host reports a config digest

- **WHEN** a metric's resource carries `container.image.id` equal to a platform config of the
  queried index
- **THEN** that metric counts

### Requirement: A sighting known only by name and tag is approximate

A record with no digest attribute SHALL match when `container.image.name` and
`container.image.tags` name the queried image. It SHALL count as seen, and the answer SHALL carry
`"approximate": true` when the newest sighting matched this way.

#### Scenario: A CSV export without digests protects the image

- **WHEN** a CSV export, turned into OTLP by the Collector, names `team/app:1.2` yesterday
- **THEN** `last_seen` is yesterday and `approximate` is true

### Requirement: A silent source fails the answer

The answer SHALL fail, with a non-zero exit and nothing on stdout, when an `otlp-file` source's
newest sighting is older than its `max_staleness`, when its oldest is newer than `since`, or when
a `command` source fails.

#### Scenario: A Collector stopped

- **WHEN** a source's newest sighting is ten days old and its `max_staleness` is `2d`
- **THEN** `knock usage answer` exits non-zero and `knock purge` protects the tag
