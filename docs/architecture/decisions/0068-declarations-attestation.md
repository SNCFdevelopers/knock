# 68. The operator declares for regis in a signed attestation

Date: 2026-12-18

## Status

Proposed

Amends [66. A policy declares annotations in a template](0066-policy-template-annotations.md).
Follows regis ADR local/0023, operator declarations come from a signed attestation.

## Context

ADR 0066 let a policy write `io.regis.*` annotations, and regis read them as the operator's word.
Nothing proves who wrote an annotation. A correction waits for the next placement, since it makes
a new digest. regis now reads the operator's declarations from a signed in-toto attestation only.
It reads an annotation as the producer's word.

## Decision

- **A `declarations` block**, on the policy and on each import, in the shape regis `--meta` takes:
  `analyzers.<analyzer>.<field>`. The import wins, field by field.
- **knock signs them** in a `https://regis.dev/predicate/declarations/v1` attestation, on each
  image it places, before it signs the image. regis owns the predicate type.
- **knock attests again when they change.** On a kept digest, it reads back the most recent
  verified statement and compares. Removing every declaration attests an empty statement.
- **Nothing under `io.regis` on the manifest.** A template no longer accepts those keys. knock
  keeps the upstream's, since regis reads them as the producer's.
- **Registry sources only**, and a signer is needed to attest.

## Consequences

- A declaration changes without a new digest. Each reconcile costs one more cosign call per kept
  digest that already carries a declarations statement.
- A policy with declarations is refused when no signer is configured, as `admit: true` is.
- knock does not validate the analyzer names. regis does, when it reads them.

Full design: `openspec/changes/archive/2026-12-18-declarations-attestation/design.md`.
