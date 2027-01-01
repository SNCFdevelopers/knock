# 76. Require the admission with the verdict

Date: 2027-01-01

## Status

Proposed.

Amends [41. `knock verify` — read-side gate](0041-knock-verify-read-side-gate.md): the default checks
two facts. Builds on [50. knock signs the image at admission](0050-knock-signs-the-image-at-admission.md)
and [75. The last verdict signed wins](0075-the-last-verdict-signed-wins.md).

## Context

ADR 0075 lets a second signer, the orchestrator, sign the verdict of a re-judgment. That signer does
not admit: only the image signature says that knock admitted the image.

Readers did not ask for it. `knock verify` checked the verdict alone by default, and so did the
Kyverno example. An image that was never admitted passed both with a `PASSED` signed by the
orchestrator.

## Decision

- **A reader checks two things by default**: knock admitted this image (the image signature, from the
  admission signer only), and the last verdict, from any trusted signer, says `PASSED`.
- **`knock verify` without `--require`** means `image-signature,verdict`. `--require verdict` alone
  stays possible.
- **The Kyverno example asks for the image signature by its type**,
  `https://sigstore.dev/cosign/sign/v1`, with `verifyAttestationSignatures`.

Set aside:

- `verifyImageSignatures` in the Kyverno example. Like a bare `cosign verify`, it accepts an image
  that only carries attestations. knock attests every image it places with the admission key, so an
  image placed and not admitted passed: we tried it with Kyverno 1.20.
- Making `--require verdict` imply the image signature. Each name would no longer stand for one fact,
  and nobody could ask for the verdict alone.

## Consequences

- **Breaking.** A call without `--require` now refuses an image that carries a verdict and no image
  signature. Pass `--require verdict` to keep the former check.
- The holder of the re-judgment key can withdraw an admission, and can no longer replace one at these
  two readers.
- A policy written before this change keeps its hole until its owner updates it.
- An enforcer that only knows how to ask for "a signature", without its type, cannot make this check.

Full change: [openspec/changes/require-the-admission-with-the-verdict](../../../openspec/changes/require-the-admission-with-the-verdict/proposal.md).
