# 71. The verdict is a SLSA Verification Summary Attestation

Date: 2026-12-20

## Status

Proposed

Builds on [70. knock attests the regis report an admission was judged on](0070-attest-the-admission-report.md).
Supersedes the `scan/v1` predicate of `knock attach`.
Amended by [72. Only a judged artifact is admitted](0072-only-a-judged-artifact-is-admitted.md):
a severity threshold is read as `scan-threshold`, not as a verdict.
Amended by [75. The last verdict signed wins](0075-the-last-verdict-signed-wins.md): readers order
verdicts by the time they were signed, not by `timeVerified`.
Amended by [78. A verdict holds in the repository it names](0078-a-verdict-holds-in-the-repository-it-names.md).

## Context

knock wrote its verdicts in its own predicate, `https://knock.dev/predicate/scan/v1`. A reader
that requires "this digest passed this policy" had to learn that schema. SLSA defines that
statement: the Verification Summary Attestation (VSA v1). Kyverno and `slsa-verifier`-style tools
can require it without knowing knock.

## Decision

- **Admission signs a VSA** after the report and before the image signature. It is `PASSED`:
  knock only places what the orchestrator approved.
- **The policy is the playbook**: `playbook.source` URI and digest (regis #1012), else the
  `ruleset_hash`. A report naming neither cannot back a verdict and is withheld.
- **The input is the report**: its predicate type and the sha256 of its canonical JSON.
- **`timeVerified` is the report's analysis time**: a verdict is never younger than its findings.
- **No expiry field**: the reader refuses a verdict older than it tolerates.
- **Tiers** go in `verifiedLevels` as `REGIS_TIER_<tier>`.
- **`knock attach --fail-on` signs a VSA** whose policy is the threshold. `scan/v1` is removed.
- **`knock verify --require verdict`** reads the newest verdict by `timeVerified`.

## Consequences

- One verdict type to require at the cluster, whoever judged.
- A re-judgment (uske, its own key) writes a new VSA; the newest wins at every reader.
- `knock verify` no longer reads severity counts: the threshold is judged when the verdict is
  written.

Full design: `openspec/changes/verdict-as-slsa-vsa/proposal.md`.
