# 70. knock attests the regis report an admission was judged on

Date: 2026-12-19

## Status

Proposed

Builds on [55. Stage and promote rebuilds](0055-stage-and-promote-rebuilds.md) and
[69. A rebuild's lineage is a SLSA provenance](0069-lineage-as-slsa-provenance.md).

## Context

A new playbook must re-judge every placed image. `regis evaluate <report>` replays a playbook on an
existing report, without a new scan. Nothing kept the report an admission was judged on, and a new
scan judges other findings: the vulnerability database moves daily, tools change, the upstream may
be gone.

## Decision

- **The orchestrator hands the report** in the approved plan: `evidence.report` on a
  `ReconcilePlan` entry, and on a `StagedRebuilds` entry for the second verdict. It is a path,
  relative to the document, outside the approval key.
- **knock checks it judged the approved digest** (`request.digest` of the report): the source
  digest under `--apply-plan`, the staged digest under `promote`.
- **knock signs it** on the placed digest as `https://regis.dev/predicate/report/v1`, with the
  admission signer, last before the image signature. regis owns the type and the schema.
- **Fail closed**: with `admit: true`, an entry without a report, or with one that judged another
  digest, is withheld (`report-missing`, `report-mismatch`), or refused by `promote` before any copy.
  An unreadable report file fails the run (exit 3).
- **The verdict is another object** (#389): the report does not depend on the playbook.

## Consequences

- An orchestrator that admits must keep each report and name it in the plan.
- A hardening-only rebuild carries the report its source was judged on.
- A refused version has no placed digest: its report is out of scope here.
- Report size against a transparency log's limits is not measured yet.

Full design: `openspec/changes/attest-admission-report/proposal.md`.
