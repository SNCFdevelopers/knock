# 66. A policy declares annotations in a template

Date: 2026-12-18

## Status

Proposed

Amended by [68. The operator declares for regis in a signed attestation](0068-declarations-attestation.md):
a template no longer accepts `io.regis.*`, and knock no longer deletes the upstream's.

Builds on [1. MirrorPolicy format](0001-mirror-policy-format.md). Extends to
`org.opencontainers.image.source` the rule of
[20. Propagate `.revision`, omit when undeclared](0020-revision-semantics.md).

## Context

regis guesses what an image is from its repository name and its labels. The operator knows, and had
nowhere to say it. knock also wrote the upstream image reference in
`org.opencontainers.image.source`, which OCI defines as the URL of the source code.

## Decision

- **A template, as in a Kubernetes Deployment.** `spec.template.metadata.annotations` applies to
  everything the policy places. An import's own `template` overrides it, key by key.
- **knock copies the keys and does not interpret them.** An `identity` block would have tied the
  schema to one consumer.
- **An allowlist guards the stamp.** A template can set `io.regis.*` and
  `org.opencontainers.image.source`. `KNOCK_LABEL_PREFIX` cannot be under `io.regis`.
- **knock owns `io.regis` on what it places.** When the source is a registry, knock deletes the
  upstream's `io.regis.*` annotations, on the index and on each platform manifest. regis trusts
  these keys as the operator's word. `setLabels` refuses them, and `org.opencontainers.image.source`
  too: a config label reads as the producer's word.
- **Values are checked.** A value has 1 to 1024 characters and no control character.
  `org.opencontainers.image.source` takes an `https://` URL.
- **knock no longer makes up `org.opencontainers.image.source` for an image.** It writes the declared
  value, or nothing. With a git source it still writes the URL it fetched, and a template cannot
  change it.

## Consequences

- Breaking for a consumer that read the upstream image in `org.opencontainers.image.source`. It reads
  `org.opencontainers.image.base.name` instead.
- Changing a template does not annotate again the images already placed. They keep their old
  annotations until their next placement. Both forms coexist.
- An import can override a key of the policy, not remove it. An empty value is refused.
- A producer's `io.regis.*` annotations are lost. The operator declares them again in the template.
- A policy that sets an `io.regis.*` label with `setLabels` no longer parses. It moves to the template.
- A platform manifest that loses an annotation gets a new digest. An upstream attestation that names
  the old digest no longer matches it. The other platforms keep theirs.
- An upstream key that contains `=` or an unprintable character stays. `regctl` cannot delete it, and
  regis asks for no such key.
- A copied image keeps the `org.opencontainers.image.source` its upstream manifest declares. Before,
  knock overwrote it.
- A template value is what the operator declares. knock does not check it.
- Another consumer's prefix needs a change in knock.

Full design: `openspec/changes/archive/2026-12-18-policy-template-annotations/design.md`.
