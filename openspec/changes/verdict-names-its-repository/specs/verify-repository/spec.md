## ADDED Requirements

### Requirement: a verdict holds only in the repository it names

`knock verify` SHALL refuse an image when the winning `verdict` or `scan-threshold` names, in
`resourceUri`, another repository than the one read, or none. The message SHALL show both names.
`KNOCK_VERIFY_REMAP_IDENTITY` SHALL add, for a repository under a declared `prefix`, the name obtained
by replacing that prefix with `signed_prefix`.

#### Scenario: Admitted image copied under another name

- **WHEN** `lib/redis`, admitted, is copied with its referrers to `lib/nginx`
- **THEN** `knock verify` on `lib/nginx` exits 1 and names both repositories

#### Scenario: Promoted out of staging

- **WHEN** `knock promote` copied the image to its destination and admitted it there
- **THEN** `knock verify` on the destination exits 0

#### Scenario: Declared replica

- **WHEN** the image is read in a replica whose prefix is declared, and the rest of the name matches
- **THEN** `knock verify` exits 0
