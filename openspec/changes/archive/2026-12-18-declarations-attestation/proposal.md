---
summary: >-
  A MirrorPolicy declares what regis reads in a declarations block. knock signs it in a
  regis declarations/v1 attestation on each image it places, and attests again when it
  changes. knock writes no io.regis annotation any more.
---

# Proposal

Issue served: SNCFdevelopers/knock#380 (stamp the upstream image reference, reoriented).

## Why

- regis now takes the operator's declarations from a signed attestation (regis ADR local/0023).
  It reads a manifest annotation as the producer's word.
- An annotation knock writes under `io.regis` would fail regis's `product-not-self-declared` rule.
  It would also stay stale until the next placement.

## What Changes

- `spec.declarations.analyzers` and the same block on each import, merged field by field.
- knock attests them as `https://regis.dev/predicate/declarations/v1` on each image it places.
- On a kept digest, knock attests again when the declarations differ from the latest statement.
- **BREAKING** for `main` only, never released: a template refuses `io.regis.*`.
- knock no longer deletes the upstream's `io.regis.*` annotations.

## Not in this change

- The upstream image reference: regis reads it in knock's `transform/v1` predicate.
- Checking analyzer names against regis's schemas.

## Impact

- Code: `mirror_policy`, `policy_merge`, `expand`, `declarations`, the registry reconcile, the
  attestor port and its cosign adapter. `annotate` loses `drop_prefix`.
- Docs: reference, two examples, arc42 section 8, ADRs 0066 and 0068.
