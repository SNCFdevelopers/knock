## ADDED Requirements

### Requirement: each operation emits a span

`knock reconcile` and `knock promote` SHALL emit a span for each plan, placement and rebuild, with the
policy, the image name and its digest when it is known. The spans SHALL be children of a span of the
run.

#### Scenario: The caller has a trace

- **WHEN** `TRACEPARENT` names a recorded span
- **THEN** the span of the run is its child

#### Scenario: knock runs alone

- **WHEN** `TRACEPARENT` is absent or unreadable
- **THEN** the spans of the run form one trace

### Requirement: the status tells the health of the tool

A span SHALL be in `ERROR` when its operation failed, and `OK` otherwise. An operation withheld for
want of an accepted verdict SHALL be `OK`.

#### Scenario: No accepted verdict

- **WHEN** an approved image comes without a report that accepts it
- **THEN** its span is `OK`, with the outcome `withheld` and the reason

#### Scenario: The registry does not answer

- **WHEN** the source or the destination cannot be read
- **THEN** a `knock plan` span is in `ERROR`, and no image is reported as withheld

### Requirement: telemetry never changes a run

Spans SHALL be sent only when a standard variable names an OTLP endpoint. The exit code and what is
placed SHALL be the same with no endpoint, a collector that does not answer, an invalid variable or a
missing SDK.

#### Scenario: A silent collector

- **WHEN** the collector accepts the connection and never answers
- **THEN** knock gives up 5 seconds after the end of the run, with the same exit code

### Requirement: a span carries no secret

A span SHALL NOT carry a credential, a token, a URL or the text of an error.

#### Scenario: An operation fails

- **WHEN** the error of a registry quotes a signed URL
- **THEN** the span carries the class of the error only
