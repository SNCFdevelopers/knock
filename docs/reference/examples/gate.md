# Gate between plan and apply

knock places nothing an evaluator has not seen. `reconcile --plan-out` writes a
[`ReconcilePlan`](../schemas/reconcile-plan.md): one entry per import, update or rebuild the run
would perform, each with the source digest to evaluate. The orchestrator evaluates
`{source}@{sourceDigest}` with the playbook of the policy's regime, **removes the refused
entries**, and runs `reconcile --apply-plan` on what remains. Absence is refusal.

On each entry it keeps, the orchestrator writes `evidence.report`: the path of the regis report
the verdict was reached on, relative to the plan. With `admit: true`, knock checks that the
report judged the entry's source digest and concludes that the image is accepted, and signs it on the placed digest as
`https://regis.dev/predicate/report/v1`. It then signs the verdict reached on it, a SLSA VSA
that names the playbook the report applied, and signs the image last. A new playbook then re-judges
the placed image with `regis evaluate` on that report, without a new scan. An entry without a
report, or with one that judged another digest, or does not name exactly one playbook, is
`withheld` (`report-missing`, `report-mismatch`).

knock reads the conclusion in `playbooks[0].conclusion` and derives none from the tier or the rules.
Only `accepted` admits. `refused`, `inconclusive` or no conclusion is `withheld`
(`conclusion-mismatch`). regis writes one since `schemaVersion` 9, when the playbook marks the
tiers that accept an image with `accepts: true`.

Each entry also says whether the policy **builds** an image (`transformed: true`, it resolves a
transform onto the entry) or copies the source, and whether its transform alone sends the image
to a staging registry (`staged: true`). Neither is part of what binds an approval.

The orchestrator can also order a repair, by writing `remediate: {epoch}` on an entry it keeps.
knock then applies the import's `remediate:` steps to that operation, and builds and stages the
image even when the policy only copies. The order is withheld when the import declares no
`remediate:` (`remediation-undeclared`) or the run has no `--stage-to` (`remediation-unstaged`).
See the [repair example](repaired.md). The report of a source to repair may conclude `refused`: the
repaired image inherits nothing from it, and is judged on its own report before `promote`.

[`docs/examples/gate/redis.yml`](../../examples/gate/redis.yml)

[`docs/examples/gate/plan.json`](../../examples/gate/plan.json) ·
[`report-7.2.5.json`](../../examples/gate/report-7.2.5.json) (abridged)

What `--apply-plan` guarantees:

- an operation is applied only if an entry matches its policy, destination, tag, kind **and source
  digest**: an upstream re-push after the plan was written is withheld, never placed unjudged;
- a refused operation is reported `withheld` and touches nothing already placed: a refused update
  keeps the old digest in service, and a floating alias never moves onto a refused import;
- with `admit: true`, only approved placements are signed.

See the [design](../../../openspec/changes/archive/2026-09-19-gate-between-plan-and-apply/design.md).

## Placing an image by exception

A person may decide to place an image the verdict refuses. The orchestrator keeps its entry in the
plan and writes `exception` on it, in place of `evidence`:

[`docs/examples/gate/plan-exception.json`](../../examples/gate/plan-exception.json)

knock places, stamps and scans the image as usual, then signs the exception on the placed digest. It
does not sign the image, nor a verdict: the image is placed, not admitted. See
[An image placed by exception](../../explanation/attestations.md#an-image-placed-by-exception).

- `by`, `why` and `at` are required. When one is missing or empty, knock refuses the whole plan
  (exit 3) and places nothing. So it does when no `KNOCK_ATTEST_SIGNER` is configured.
- `exception` excludes `evidence` and `remediate` on the same entry: the plan is refused too.
- The exception holds for the entry's source digest. An upstream re-push is withheld, as for any
  other entry.
- A rebuild that only hardens is placed under the exception of its source. One whose transform
  changes what the image does is `withheld` (`exception-staged`): it is judged by its own digest, which
  the exception does not name.

## Judging what a rebuild produced

The plan lets an evaluator judge a **source** digest. For a policy that declares a `transform`,
the bytes worth judging are the ones knock builds. Give `--apply-plan` a staging registry and it
holds there, instead of placing it, every image the plan orders remediated and every rebuild
whose transform changes what the image does (`setUser`, `removePackages`, see the
[hardened runtime example](hardened-runtime.md)):

```bash
knock reconcile policies/ --plan-out plan.json
# evaluate each {source}@{sourceDigest}, remove the refused entries
knock reconcile policies/ --apply-plan plan.json --stage-to staging --staged-out staged.json
# evaluate each {staged}@{stagedDigest}, remove the refused entries
knock promote policies/ --staged staged.json
```

`staging` is a name from `KNOCK_REGISTRIES`. The run writes a
[`StagedRebuilds`](../schemas/staged-rebuilds.md) file: one entry per held image.

[`docs/examples/gate/staged.json`](../../examples/gate/staged.json) ·
[`report-7.2.5-staged.json`](../../examples/gate/report-7.2.5-staged.json) (abridged)

The orchestrator hands the report of the second verdict the same way, in `evidence.report` of each
staged entry it keeps. With `admit: true`, `promote` refuses an entry without one, or with one that
judged another digest than `stagedDigest` or does not conclude `accepted`, before it copies anything.

What the two commands guarantee:

- a held image carries its stamp, its SBOM and its signed attestations in staging, and is **not
  signed as admitted**; its destination tag is left exactly as it was, and no alias moves onto it;
- copies are placed directly: a copied image is byte-identical to the source the plan judged; so
  is a rebuild that only hardens (`injectCA`, `dropSetuid`, ...), a placement invariant nobody
  judges again;
- a rebuild whose transform changes what the image does is **only** applied this way: without
  `--stage-to`, `--apply-plan` refuses the whole plan before applying anything;
- `promote` places only what the file still names, and trusts the file for nothing else. It checks
  that the policy declares the destination, that the staged repository is that destination under a
  registry of the roster, that the staged tag still resolves to the evaluated digest, and that the
  image's stamp names the entry's policy, import, variant and source digest;
- the image is copied **by digest with its referrers**, the SBOM and the signed attestation are
  looked for at the destination, and only then is the tag written. With `admit: true` the report
  is attested and the image signed, and the aliases recorded in the entry follow;
- an entry that fails does not stop the others, and the command exits non-zero. Promoting the same
  file twice changes nothing. An image that is never promoted is planned again on the next pass.

**The staging registry must not be one consumers pull from.** knock refuses one that is also a
destination of the policy, and cannot know more. A registry that lives for the run is the simplest
form; it must hold every layer of the images rebuilt in one pass, base layers included. knock never
deletes from it. See [ADR 0055](../../architecture/decisions/0055-stage-and-promote-rebuilds.md).
