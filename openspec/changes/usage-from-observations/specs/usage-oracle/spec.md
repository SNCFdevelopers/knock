## ADDED Requirements

### Requirement: knock answers the usage oracle from several sources

`knock usage answer` SHALL read one usage query on stdin and print one usage answer on stdout.
`last_seen` SHALL be the newest sighting of the queried digest across every source listed in
`KNOCK_USAGE_SOURCES` since `since`, or null when no source saw it.

#### Scenario: The newest sighting wins

- **WHEN** a file source saw the digest three days ago and a command source answers yesterday
- **THEN** `last_seen` is yesterday's timestamp

#### Scenario: A platform manifest stands for its index

- **WHEN** the query names an index digest and a file holds a sighting of one of its platform
  manifests
- **THEN** that sighting counts

### Requirement: A sighting known only by tag is approximate

A sighting without `digest` SHALL match when its `image_ref` equals the query's. It SHALL count
as seen, and the answer SHALL carry `"approximate": true` when the newest sighting matched this way.

#### Scenario: A CSV export without digests protects the image

- **WHEN** a file holds `registry.example/team/app:1.2` seen yesterday, with no digest
- **THEN** `last_seen` is yesterday and `approximate` is true

### Requirement: A silent source fails the answer

The answer SHALL fail, with a non-zero exit and nothing on stdout, when a file source's newest
observation is older than its `max_staleness`, when its oldest observation is newer than `since`,
or when a command source fails.

#### Scenario: A collector stopped

- **WHEN** a file source's newest observation is ten days old and its `max_staleness` is `2d`
- **THEN** `knock usage answer` exits non-zero and `knock purge` protects the tag

#### Scenario: The history is too short

- **WHEN** a file source starts after `since`
- **THEN** `knock usage answer` exits non-zero

### Requirement: The observation format is published

knock SHALL publish the JSON Schema of an observation, derived from its model. A line that does
not validate SHALL fail the answer and name the file and the line.

#### Scenario: A malformed line

- **WHEN** a JSONL file holds a line without `seen_at`
- **THEN** the answer fails and names that file and line
