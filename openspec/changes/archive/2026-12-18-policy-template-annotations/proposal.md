---
summary: >-
  A MirrorPolicy declares annotations for the images it places, in a
  Kubernetes-style template. knock copies them next to its stamp, and no
  longer fills image.source with the upstream image reference.
---

# Proposal

Issue served: SNCFdevelopers/knock#373 (declare image identity in MirrorPolicy).

## Why

- **regis guesses what an image is.** It maps the repository name to an endoflife.date product, and
  looks for the source repository in labels. A wrong guess gives a wrong verdict. The operator knows
  the answer, and already declares the image in a `MirrorPolicy`.
- **The stamp misuses one OCI key.** `org.opencontainers.image.source` is the URL of the source code.
  knock writes the upstream image reference there, which `org.opencontainers.image.base.name`
  already carries.

## What Changes

- `spec.template.metadata.annotations`, and the same block on each import. The import wins, key by
  key.
- knock copies these annotations as is onto what it places, next to its stamp.
- A policy can set `io.regis.*` and `org.opencontainers.image.source` only. Any other key is refused
  when the policy is parsed, and by the published JSON Schema.
- `KNOCK_LABEL_PREFIX` is refused under `io.regis`, so the two namespaces stay apart.
- **BREAKING**: for an image, knock no longer writes `org.opencontainers.image.source` unless the
  template declares it. A consumer that read the upstream image there reads
  `org.opencontainers.image.base.name`.

## Not in this change

- Restamping what is already placed. A template reaches an image at its next placement.
- A configurable allowlist. It waits for a second consumer.
- Template labels. Kubernetes caps a label value at 63 characters, and knock writes annotations.

## Impact

- Code: `mirror_policy`, `policy_merge`, `expand`, `stamp`, both placement paths, `config`.
- Docs: policy and configuration reference, an example, arc42 section 8, ADR 0066.
