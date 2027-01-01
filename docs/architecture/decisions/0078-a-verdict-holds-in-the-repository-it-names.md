# 78. A verdict holds in the repository it names

Date: 2027-01-01

## Status

Proposed.

Amends [41. `knock verify` — read-side gate](0041-knock-verify-read-side-gate.md) and
[71. The verdict is a SLSA Verification Summary Attestation](0071-the-verdict-is-a-slsa-vsa.md).

## Context

A signature and a verdict bind a digest, not a name. Whoever can push to the registry can copy an
admitted image, with its signatures, over another one. `knock verify` and the Kyverno example both
accepted it: an admitted `redis` passed for `nginx`.

knock already writes the repository in the verdict (`resourceUri`), and SLSA asks a verifier to
compare it with the value it expects. No reader did.

A registry that replicates another one serves the same verdicts under another host, and sometimes
another path. Comparing names refuses them all.

## Decision

- **A reader refuses a verdict that names another repository than the one it reads**, or none. It
  looks at the verdict that wins, and never falls back to an older one. The same holds for
  `scan-threshold`.
- **The comparison is exact, host included.**
- **A reader declares the replicas it reads**: `KNOCK_VERIFY_REMAP_IDENTITY` lists prefixes, each with
  the prefix its verdicts name. The rule is the `remapIdentity` of containers-policy.json(5), which
  Podman and Skopeo apply to signatures. A verdict signed under the replica's own name is accepted
  too. In Kyverno, the same mapping is a `replace` in the policy.

Set aside:

- Comparing the path without the host. An image held in a staging registry under the same path would
  pass, and a replica that changes the path would still be refused.
- Making the check optional. A replica would turn it off, and accept any copied image again.
- Ignoring a verdict that names another repository, to read the one before. A `FAILED` could then be
  skipped.

## Consequences

- **Breaking.** A reader of a replica refuses every image until it declares the replica. So does a
  reader that reaches the registry under another host name than the one knock pushed to.
- An image moved by hand to another repository, signatures included, no longer passes there. Place it
  with knock, or admit it there with `knock admit`.
- The tag is not compared: a tag moved to another admitted image of the same repository still passes.
  Deploy by digest to rule it out.
- `--require image-signature` alone does not read a name.

Full change: [openspec/changes/verdict-names-its-repository](../../../openspec/changes/verdict-names-its-repository/proposal.md).
