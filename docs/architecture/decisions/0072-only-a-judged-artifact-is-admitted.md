# 72. Only a judged artifact is admitted

Date: 2027-01-01

## Status

Proposed.

Completed by [74. Place an image by exception](0074-place-by-exception.md), which says how an image
is placed despite its verdict, and by
[77. Sign only what the report concludes](0077-sign-only-what-the-report-concludes.md), which says how
knock knows that the image was accepted.

Amended by [79. Admit an image where it is](0079-admit-an-image-where-it-is.md): an admitted image is
judged, accepted and signed, and knock did not always place it.

Amends [50. knock signs the image at admission](0050-knock-signs-the-image-at-admission.md):
`admit: true` stops being an assertion about everything a policy places. Supersedes
[53. knock signs a standalone artifact at admission](0053-knock-signs-a-standalone-artifact-at-admission.md):
a git source refuses `admit` again. Builds on
[70. knock attests the regis report an admission was judged on](0070-attest-the-admission-report.md)
and [71. The verdict is a SLSA Verification Summary Attestation](0071-the-verdict-is-a-slsa-vsa.md).

## Context

ADR 0050 says a signature means the image was admitted, and that `admit: true` is a policy-level
assertion, not a verdict per digest. It expected the gap to close once a gate existed. The gate
exists: under `--apply-plan` and `promote`, knock admits nothing without a report. A plain
`reconcile` still signs what nobody judged, so the same signature means two things.

## Decision

- **An admitted image was judged, accepted, placed and signed.**
- **A copy or a purely additive rebuild inherits its source's verdict.** knock checks the report
  against the source digest, then signs the digest it places. That digest differs: the stamp changes
  a copy's, and a transform that only adds (internal CAs, package mirrors, timezone) changes a
  rebuild's. An image whose transform alters behavior, or that was remediated, inherits nothing: it
  is held in staging and judged by its own digest before `promote` places it.
- **A placed image is not an admitted one.** Without an accepted verdict, knock may place and
  stamp an image, but does not sign it.
- **knock refuses to sign without a report.** A `reconcile` of an `admit: true` policy without
  `--plan-out` or `--apply-plan` is refused at plan time (`ConfigError`, exit 3), dry run included.
  The attestation backfill never signs.
- **A git-sourced skill is placed, not admitted.** Nothing judges a skill today, so `admit: true`
  on a git source is a validation error, which `knock lint` reports.
- **A severity threshold is not a verdict.** `knock verify --require verdict` reads only a VSA that
  names a regis report. The VSA of `knock attach --fail-on` answers `--require scan-threshold`.

Two alternatives were set aside. "Admitted" could mean "placed and signed by knock", as the code
does today: the signature then proves the passage through knock, not a judgment. It could also mean
"accepted by the orchestrator", before placement: the proof would then live in a journal, not on
the image. Judging every rebuild by its own digest was set aside too: each additive rebuild would
need a second judgment. For skills, the human review of the policy could count as the judgment: the signature
would then again mean two things.

## Consequences

- The image signature alone proves that a verdict exists, on the image or on the source it inherits
  from. Its content is in the SLSA VSA.
- A flaw that an additive transform introduces is not judged at admission.
- A registry policy with `admit: true` needs an orchestrator that hands over a report.
- A re-judgment must name its regis report in `inputAttestations`, or `verdict` ignores it.
- Turning `admit` on does not sign what is already placed: each image must be judged again.
- An enforcer that requires knock's signature refuses a knock-placed skill. This reopens when a
  judge for skills exists.

Full change: [openspec/changes/only-judged-is-admitted](../../../openspec/changes/only-judged-is-admitted/proposal.md).
