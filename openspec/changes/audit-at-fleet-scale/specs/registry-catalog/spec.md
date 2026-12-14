# registry-catalog Specification

## ADDED Requirements

### Requirement: The catalog walk is complete or fails

Every command that walks a registry's catalog (`audit`, `purge`, `gc`) SHALL read all of its pages.
When knock cannot establish that it has read the whole catalog, the command SHALL fail with a
non-zero exit code and SHALL NOT act on a partial list.

#### Scenario: Catalog spanning several pages

- **WHEN** a registry holds 250 repositories and serves them in pages of 100
- **THEN** the walk covers all 250 repositories

#### Scenario: Registry that repeats a page

- **WHEN** a registry answers the request for the next page with names knock already received
- **THEN** the command fails, and the error says the catalog could not be read completely

#### Scenario: A later page fails

- **WHEN** the first page is read and the second returns an error
- **THEN** the command fails without auditing or deleting anything in that registry

#### Scenario: Registry that pages only on request

- **WHEN** a registry returns its whole catalog, ignoring `last`, unless the request sets a page size
- **THEN** the walk covers every repository and the command does not fail

#### Scenario: Registry order is not alphabetical

- **WHEN** a registry lists `lib/redis` before `lib-extra/foo`
- **THEN** the walk covers both and the command does not fail

#### Scenario: Empty page before the end

- **WHEN** a page is empty but announces a next page
- **THEN** the command fails
