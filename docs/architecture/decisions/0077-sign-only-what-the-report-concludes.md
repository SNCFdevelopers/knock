# 77. Sign only what the report concludes

Date: 2027-01-01

## Status

Proposed.

Completes [72. Only a judged artifact is admitted](0072-only-a-judged-artifact-is-admitted.md) and
[75. The last verdict signed wins](0075-the-last-verdict-signed-wins.md).

## Context

knock signed `PASSED` after checking that the report judged the right digest against one playbook. It
did not read what the report said of the image. A report on the tier `rejected` was signed `PASSED`,
with the level `REGIS_TIER_REJECTED`. `knock sign-verdicts` took its result from the orchestrator in
the same way. The signed verdict and the report it cites could then say opposite things.

A tier is a name that each playbook chooses, so knock could not tell an accepting tier from another.
Since `schemaVersion` 9, a regis report says it in `playbooks[].conclusion`: `accepted`, `refused` or
`inconclusive`. The field is absent when the playbook marks no tier with `accepts`.

## Decision

- **knock signs a result only when the report concludes the same**: `PASSED` needs `accepted`, and
  `FAILED` needs `refused`. `inconclusive`, an absent conclusion and an unknown value back neither.
- **knock still judges nothing.** It reads the conclusion and derives none from the tier, the score or
  the rules.
- **At admission, any other conclusion places nothing.** `reconcile --apply-plan` withholds the
  operation, and `promote` refuses the entry before any copy, with the reason `conclusion-mismatch`.
- **`knock sign-verdicts` refuses the entry**, with the same reason.
- **An image that inherits its verdict is checked on the report of its source**, for a copy and for a
  rebuild that only adds.
- **The source of an image held in staging may be refused.** A repair is ordered because the source
  was refused. The repaired image inherits nothing: `promote` reads the conclusion of its own report.

Set aside:

- Reading the tier or the critical rules. knock would then hold a second copy of the rules of regis.
- A setting that names the accepting tiers. The playbook already says it, and the report carries it.
- Signing `FAILED` on an inconclusive report, as the cautious choice. The signed verdict would say
  more than the report it cites. A tool failure would also withdraw a sound image.
- Accepting a report without a conclusion, for older versions of regis. Nothing would then tell a
  refused image from an old report.

## Consequences

- **Breaking.** An admission needs a regis that writes `schemaVersion` 9, and a playbook that marks its
  accepting tiers. The playbook built into regis marks none.
- A re-judgment that ends inconclusive leaves the last verdict in force. `--max-age` is what bounds it.
- An orchestrator cannot withdraw an admission by its own decision: it needs a report that concludes
  `refused`.
- This binds the command, not the holder of the key, who can sign a verdict with cosign.
- A policy without `admit: true` is unchanged: knock places the image, signs no verdict and reads no
  report. So is an [exception](0074-place-by-exception.md).

Full change: [openspec/changes/sign-what-the-report-concludes](../../../openspec/changes/sign-what-the-report-concludes/proposal.md).
