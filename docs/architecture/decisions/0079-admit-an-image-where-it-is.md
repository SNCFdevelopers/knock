# 79. Admit an image where it is

Date: 2027-01-01

## Status

Proposed.

Amends [72. Only a judged artifact is admitted](0072-only-a-judged-artifact-is-admitted.md): an
admitted image is no longer always one that knock placed. Builds on
[77. Sign only what the report concludes](0077-sign-only-what-the-report-concludes.md).

## Context

knock admitted only what it copied or rebuilt. An image built in-house, or already in the registry,
had to be copied by a policy, and the stamp gave the copy a new digest. A cluster that requires an
admission for a whole registry refused these images, so an adopter copied everything or left a gap.

The proof does not need the copy. It binds a digest to a report, a verdict and a signature.

## Decision

- **An admitted image was judged, accepted and signed.** knock placed it, or admitted it in place.
- **`knock admit <image>@<digest> --report <file>`** signs the report, the verdict and the image on
  that digest. It copies, tags and stamps nothing. The report must be about that digest and conclude
  `accepted`: nothing is inherited here.
- **The platform declares where it may be used.** `KNOCK_ADMIT_IN_PLACE` lists hosts, namespaces or
  repositories. It is empty by default, and the command then refuses every image.
- **knock says that it did not place the image**: it signs an in-toto SCAI attribute,
  `ADMITTED_IN_PLACE`, before the rest. It signs no lineage and attaches no SBOM.
- **A stamp that no signed lineage backs is refused.** Signing that image would vouch for an origin
  that knock never gave it.
- **An image is admitted once.** The same report again changes nothing. Any other report goes through
  `knock sign-verdicts`, so that a pipeline run again cannot undo a withdrawal.
- **`knock audit --in-place`** reports these images apart. `--fail-on-uncovered` then does not count
  them as gaps.
- **The front door stays the only way in for an external image.** Copying also brings availability,
  hardening, the stamp and the SBOM. Admission in place is for what is already inside.

Set aside:

- A policy whose source and destination are the same image. `reconcile` stamps what it places and
  deletes the tags that fall out of its selection. Each of its steps would need to be turned off.
- The command without a list of repositories. An external image pushed by hand could then be admitted
  anywhere. No reviewed file would say where that is allowed.
- Only the absence of a stamp, without a signed statement. An image that lost its stamp would read
  the same.

## Consequences

- The list prevents a mistake, not an attack: whoever holds the admission key can sign without
  knock. See the [threat model](../../explanation/threat-model.md).
- No person is named. The signature says which key admitted the image, not who ran the command.
- Readers need no change: `knock verify` and the Kyverno example check the same two facts.
- A blast-radius query that reads the stamp or knock's SBOM does not find these images.
- An orchestrator that compares the registry with its own journal sees an admitted image that it
  never ordered.
- With an empty `KNOCK_LABEL_PREFIX`, the stamp is only a standard key that other tools write too.
  `knock admit` then does not check it, and `knock audit` may count the image as covered.

Full change: [openspec/changes/admit-in-place](../../../openspec/changes/admit-in-place/proposal.md).
