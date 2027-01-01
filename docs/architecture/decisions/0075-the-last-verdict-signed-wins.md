# 75. The last verdict signed wins

Date: 2027-01-01

## Status

Proposed.

Amends [71. The verdict is a SLSA Verification Summary Attestation](0071-the-verdict-is-a-slsa-vsa.md):
readers no longer order verdicts by `timeVerified`.

Completed by [77. Sign only what the report concludes](0077-sign-only-what-the-report-concludes.md):
the result of a re-judgment must match the conclusion of its report.

## Context

ADR 0071 lets an orchestrator judge a placed image again and sign a new VSA, with its own key. It
says that the newest wins, by `timeVerified`. No command signed one (issue #420, the verdict of a re-judgment).

`timeVerified` is the time of the analysis, so that a verdict is never younger than its findings. A
changed playbook is replayed on the report of the admission, without a new scan. The new verdict
then has the same `timeVerified` as the first one, and nothing says which holds.

Kyverno meets the same question. Since 1.20 it keeps the newest attestation of a type across the
signers a policy names. It reads the time of the signature in a transparency log or a timestamp
authority. Without one, it reads a field of the predicate, from a fixed list of names that holds
neither `timeVerified` nor any URI.

## Decision

- **The last verdict signed wins.** Each VSA knock writes carries `timestamp`, the time of the
  signature, and readers order by it. A `FAILED` wins a tie. A VSA without `timestamp` is ordered by
  its `timeVerified`.
- **`timeVerified` stays the time of the analysis.** `--max-age` reads it on the verdict that wins: a
  replayed playbook never makes findings younger.
- **knock gives the time, not the orchestrator**, which cannot date a decision before another.
- **`knock sign-verdicts` signs re-judgments**, in a batch, on digests already placed. It copies,
  tags and stamps nothing, and does not sign the image.
- **A re-judgment confirms or withdraws an admission, it never replaces one** (issue #428).
  `PASSED` is signed only on an image that carries the admission signature. Otherwise the entry is
  refused (`not-admitted`). `FAILED` can be signed on any placed image.
- **`KNOCK_ATTEST_ADMISSION_SIGNER` names who admits**, where knock runs with another key. The image
  signature is checked against that signer only. Without it, knock checks against its own.
- **The report of a re-judgment is attested on the image**, before the verdict that cites it, as at
  the admission (ADR 0070). A report that a trusted signer already attested is not attested again.
- **The report must be about the image**: about its digest, or about a source whose verdict it
  inherits (ADR 0072). That link is read in the signed lineage, not in the annotations, which whoever
  can push an image can write.
- **A reader trusts a set of signers** (`KNOCK_ATTEST_VERDICT_SIGNERS`), next to its own. The set
  never counts for the image signature: who judges again does not admit.
- **A last verdict dated in the future is refused** (issue #438), on `timestamp` or `timeVerified`.
  Otherwise it would win over every later verdict, and never get too old. The reader does not skip
  it. Five minutes cover clocks that disagree. knock also refuses a report dated in the future
  (`report-future-dated`), so that it never signs such a verdict.
- **A signer that cannot be read is an error**, not an absence: its verdict may be the refusal.

Set aside:

- `timeVerified` as the time of the judgment, which is what SLSA means by it. The age of the findings
  would need a field of its own, and a reader that knows only SLSA would take old findings for new.
- A field named by a URI, as the VSA specification asks of an extension. Kyverno 1.20 does not read
  it. With keys and no log it then kept the admission's `PASSED` and let in an image whose last
  verdict was `FAILED`: we tried it.
- A timestamp authority for every deployment. It gives the same order, but needs one more service
  where knock signs with a key and no log.
- The report cited and not attested, as this ADR first said. What justified the change then stayed
  with the orchestrator, and no reader of the image could check it.
- Skipping a verdict dated in the future, and reading the one before. The skipped one may be
  a `FAILED`, and the image would get in on an older `PASSED`. Refusing lets the holder of a trusted key block an image, which a
  `FAILED` already does.
- A `FAILED` that always wins. A corrected playbook could then never accept the image again.

## Consequences

- A refusal reaches every reader that trusts the orchestrator's key. A reader that does not still
  sees the verdict of the admission: the key must be deployed before the first re-judgment.
- `timestamp` is not a SLSA field. Consumers of a VSA must ignore fields they do not know.
- The clocks of the signers decide the order: they must agree to less than the time between an
  admission and a re-judgment.
- A verdict dated in the future blocks its image until that attestation is deleted from the registry.
- Without a log, Kyverno 1.20 also orders by other fields, such as `metadata.timestamp`, and prefers
  some of them to `timestamp`. The example refuses a verdict with a field knock does not write. A new
  field in the VSA must then be added to the policy first.
- The Kyverno example needs 1.20, and becomes an `ImageValidatingPolicy`.
- The result of `knock attach --fail-on` has the same predicate type. Signed last, it makes that
  Kyverno policy refuse the image, never accept it. `knock verify` tells the two apart.
- An image carries one report per re-judgment made on a new report or under a new playbook. The
  last verdict names its own by digest.
- cosign writes `7.0` as `7` in what it signs. The digest of a report is taken after the same
  change, so that it is also the digest of the attested predicate.
- This check binds `sign-verdicts`, not the holder of the key, who can sign a verdict with cosign. A
  reader must ask for the admission signature too (issue #429).

Full changes: [openspec/changes/sign-a-rejudgment](../../../openspec/changes/sign-a-rejudgment/proposal.md),
[openspec/changes/rejudge-only-what-was-admitted](../../../openspec/changes/rejudge-only-what-was-admitted/proposal.md)
and [openspec/changes/refuse-a-future-verdict](../../../openspec/changes/refuse-a-future-verdict/proposal.md).
