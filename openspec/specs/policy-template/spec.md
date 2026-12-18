# policy-template Specification

## Purpose
What a MirrorPolicy may declare about the artifacts it places, how the policy and its imports
combine, and what stays knock's own to attest.

## Requirements

### Requirement: A policy declares annotations for what it places

A MirrorPolicy SHALL accept annotations under `spec.template.metadata.annotations` and under
`template.metadata.annotations` of each import. The two SHALL be merged key by key, and the import
SHALL win. knock SHALL copy the result as is onto the manifest it places, next to its stamp.

#### Scenario: The import overrides one key

- **WHEN** the policy declares a product and a source URL, and an import declares another product
- **THEN** what this import places carries the import's product and the policy's source URL

#### Scenario: The template changes alone

- **WHEN** only the template changes, and the image is already placed
- **THEN** the reconcile places nothing, and the image keeps its annotations

#### Scenario: An import tries to remove a key

- **WHEN** an import declares a key of the policy with an empty value
- **THEN** the policy is refused: an import overrides a key, it does not remove it

### Requirement: The operator alone speaks under `io.regis`

When knock places an image from a registry, it SHALL delete the `io.regis.*` annotations the
upstream declares, on the index and on each platform manifest. Only the template's SHALL remain.
`setLabels` SHALL refuse `io.regis.*` and `org.opencontainers.image.source`, with a message that
points to `spec.template.metadata.annotations`. An upstream key that contains `=` or an unprintable
character MAY stay, since `regctl` cannot delete it.

#### Scenario: The producer declared a product

- **WHEN** the upstream index and a platform manifest carry `io.regis.endoflife.product`, and the
  template declares another value
- **THEN** the placed index carries the template's value, and the platform manifest carries none

### Requirement: A template never overwrites what knock attests

A template SHALL accept only keys under `io.regis.` and the key `org.opencontainers.image.source`.
Any other key SHALL be refused when the policy is parsed, with a message that names the key. A stamp
prefix under `io.regis` SHALL be refused as a configuration error. A value SHALL have 1 to 1024
characters and no control character. `org.opencontainers.image.source` SHALL be an `https://` URL.

#### Scenario: A stamped key

- **WHEN** a template declares `io.knock.policy` or `org.opencontainers.image.base.name`
- **THEN** the policy is refused, and nothing is placed

#### Scenario: A source knock fetched

- **WHEN** a policy with a git source declares `org.opencontainers.image.source` in a template
- **THEN** the policy is refused, since knock stamps the URL it fetched

### Requirement: The source URL is declared, never made up

For an artifact mirrored or rebuilt from a registry, knock SHALL write
`org.opencontainers.image.source` only when the template declares it. The upstream image reference
SHALL stay in `org.opencontainers.image.base.name`.

#### Scenario: Declared

- **WHEN** the template declares `org.opencontainers.image.source`
- **THEN** the placed image carries that value

#### Scenario: Not declared

- **WHEN** no template declares it
- **THEN** knock does not write the key, and a copied image keeps the value its upstream manifest
  declares, if any
