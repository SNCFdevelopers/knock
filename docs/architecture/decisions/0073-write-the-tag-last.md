# 73. Write the tag last

Date: 2027-01-01

## Status

Proposed.

Completes the landing by digest of #378. Replaces the withdrawal of a tag that could not be signed
(#374), and applies to `reconcile` the order
[55. Stage and promote rebuilds](0055-stage-and-promote-rebuilds.md) gave `promote`.

## Context

`reconcile` landed an image by digest, and the stamp published the tag. The SBOM, the attestations
and the signature came after. When one failed on an `admit: true` policy, knock took the tag back:
it deleted a new tag, or moved an existing one to its previous digest.

Taking back needs a live process. A run killed between the stamp and the signature left an admitted
image under its tag without a signature, and no later run signed it: a kept digest is attested, never
signed (ADR 0072). Even in a run that succeeded, the tag named an unsigned image for the time of the
scan and the signatures.

## Decision

- **The tag is the last thing knock writes on an image**, after the stamp, the SBOM, the
  attestations and, for an admitted image, the signature. It holds for every image `reconcile`
  places from a registry, admitted or not, in the destination and in staging.
- **The stamp pushes by digest** (`regctl image mod` without `--create`). A copy inside the
  repository then writes the tag, as `promote` does.
- **One module writes the tag** (`use_cases/publisher.py`), for `reconcile` and `promote`. It places
  an image, or admits it: report, verdict, signature, then tag. Admitting takes a `JudgedReport`
  (`domain/admission.py`), which exists only once the report was checked.
- **Nothing is taken back.** A failure leaves the tag where it was. The withdrawal and the
  `withdrawn` reason are removed.
- **No alias moves onto a new tag whose import failed.**

Keeping the old order for images that are not admitted was set aside: an outage of syft or cosign
would not stop them, but knock would have two orders of writing, and an incomplete image under a tag.

## Consequences

- A tag never names an incomplete image, even after a kill.
- A failed SBOM or attestation now keeps an image that is not admitted out of its tag. The next run
  copies or builds it again, instead of adding what was missing. The backfill remains for images
  already placed, for instance when a signer or an SBOM format is added.
- An image stays untagged during the scan and the signatures, not only until the stamp: see
  [Configure Harbor for knock](../../how-to/configure-harbor.md).
- A failure leaves an untagged digest and its referrers to the registry's cleanup. That digest may be
  signed, when only the tag could not be written: it was judged and accepted.
- Git-sourced skills are unchanged.
