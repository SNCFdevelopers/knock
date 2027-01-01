# Published schemas

The machine-readable contracts knock publishes, rendered for humans. Each page has a matching
`.schema.json` for editor and CI validation. `mise run reference` writes both.

- [MirrorPolicy](mirror-policy.md) ([`mirror-policy.schema.json`](mirror-policy.schema.json))
- [Rebuild provenance (SLSA Provenance v1, build type transform/v1)](transform-provenance.md) ([`transform-provenance.schema.json`](transform-provenance.schema.json))
- [Copy attestation predicate (SLSA dependency/v1, draft)](dependency-predicate.md) ([`dependency-predicate.schema.json`](dependency-predicate.schema.json))
- [Verdict (SLSA VSA v1)](verification-summary.md) ([`verification-summary.schema.json`](verification-summary.schema.json))
- [Exception attestation predicate (in-toto SCAI v0.3)](exception-report.md) ([`exception-report.schema.json`](exception-report.schema.json))
- [Admission in place attestation predicate (in-toto SCAI v0.3)](in-place-report.md) ([`in-place-report.schema.json`](in-place-report.schema.json))
- [ReconcilePlan (the gate's plan file)](reconcile-plan.md) ([`reconcile-plan.schema.json`](reconcile-plan.schema.json))
- [StagedRebuilds (the remediated images held in staging)](staged-rebuilds.md) ([`staged-rebuilds.schema.json`](staged-rebuilds.schema.json))
- [AppliedOperations (what --apply-plan did with each operation)](applied-operations.md) ([`applied-operations.schema.json`](applied-operations.schema.json))
- [Rejudgments (the verdicts knock sign-verdicts signs)](rejudgments.md) ([`rejudgments.schema.json`](rejudgments.schema.json))
- [SignedVerdicts (what sign-verdicts did with each verdict)](signed-verdicts.md) ([`signed-verdicts.schema.json`](signed-verdicts.schema.json))
- [CoverageReport (knock audit JSON output)](coverage-report.md) ([`coverage-report.schema.json`](coverage-report.schema.json))
- [UsageAnswer (what a usage oracle prints on stdout)](usage-oracle-answer.md) ([`usage-oracle-answer.schema.json`](usage-oracle-answer.schema.json))
