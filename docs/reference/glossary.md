# Glossary

knock's vocabulary is precise: words like *stamp*, *front door*, and *blast-radius* carry specific technical meanings within the tool. This page defines each term as knock uses it.

> [!NOTE]
> **knock** was formerly named **houba** (ADR 0045). The rename is a hard pre-1.0 cutover: env prefix `HOUBA_*` → `KNOCK_*` and label prefix `io.houba` → `io.knock`. Images placed before the cutover keep their `io.houba.*` stamp; images placed after carry `io.knock.*`.

### admission

The entry of an image that was judged, accepted and signed. knock placed it, or [admitted it in place](#admission-in-place). A copy, or a rebuild whose transform only adds to the image (internal CAs, package mirrors, timezone), inherits its source's verdict. An image whose transform alters behavior, or that was remediated, is judged by its own digest in [staging](#staging). An image knock places without an accepted verdict is *placed*, not *admitted*, even when a person decided it by [exception](#exception). So is a git-sourced skill, which nothing judges today ([ADR 0072](../architecture/decisions/0072-only-a-judged-artifact-is-admitted.md)). Not to be confused with cluster admission, which Kyverno enforces at deploy time. See [Attestations](../explanation/attestations.md#the-admission-verdict).

### admission in place

The [admission](#admission) of an image where it already is, such as one built in-house, with `knock admit`. Its digest and tags do not change. knock signs that it did not place the image, and claims no [provenance](#provenance) for it. Only the repositories listed in `KNOCK_ADMIT_IN_PLACE` are open to it. See [Admit an image where it is](../how-to/admit-in-place.md).

### alias

A destination tag that tracks a moving target — for example, `{major}.{minor}` always resolves to the highest patch release in that minor, and `latest` always resolves to the highest overall release. knock maintains aliases as the tag selection changes, repointing them after each reconcile. See [redis example](examples/redis.md).

### attach (scan)

`knock attach` ingests an upstream scan report (e.g. SARIF) and stamps it as a signed OCI referrer on the image's digest, recording it as provenance without coupling it to a specific tag. The `--fail-on <severity>` flag turns `attach` into a CI gate: it exits 1 when the report contains any finding at or above the threshold, else 0. See [Attach a scan report](../how-to/attach-scan.md).

### attestation

A signed in-toto statement attached to an image digest as an OCI referrer — carrying a transform, SLSA, scan, or SBOM predicate — signed via cosign under knock's identity. Attestations travel with the digest so the evidence survives retagging. See [Attestations](../explanation/attestations.md).

### audit

`knock audit` walks the registry roster and reports front-door coverage tier by tier — uncovered < stamped < signed < has-SBOM — so operators can measure and enforce the mandate. See [Audit coverage](../how-to/audit-coverage.md).

### blast-radius

The incident-time question: "which images ship the vulnerable package, and who owns them?" knock produces the two artefacts that answer it — the stamp (lineage + owners) and the SBOM (package inventory). The actual query runs in the org's own observability stack; knock never runs it. See [Package-level SBOM](../explanation/sbom.md).

### copy path

Placement of an image whose policy declares no `transform`, and whose [plan](#plan) entry carries no [remediation](#remediation) order: the image is copied byte-for-byte via regctl and then stamped with provenance and an SBOM referrer. Contrast with the [rebuild path](#rebuild-path). See [Architecture](../explanation/architecture.md).

### coverage

The share of the fleet that carries the stamp, signature, or SBOM. knock's value is proportional to coverage, because provenance that exists on only some images cannot answer fleet-wide blast-radius queries — "coverage gates value." See [Audit coverage](../how-to/audit-coverage.md).

### deletion mode (mark / purge)

How knock removes a tag that falls out of selection. `purge` hard-deletes immediately; `mark` attaches a pending-deletion referrer for an external, usage-gated reaper to act on later. `mark` is the safe default when production usage is not yet observable. See [Deletion and retention](../explanation/deletion-and-retention.md).

### exception

The decision of a person to place one image despite its verdict. An approved plan carries it, with the person, the rationale and the date. knock places and stamps the image, and signs the exception on it. The image is *placed*, not *admitted*: knock signs neither the image nor a verdict. Not to be confused with a derogation in `uske`, a lighter track on which the image is still judged. See [An image placed by exception](../explanation/attestations.md#an-image-placed-by-exception).

### front door (stamper)

knock's defining role: the single mandatory entry point through which external images enter the org, hardening and stamping them before any workload can pull them. An image that is already inside can be [admitted in place](#admission-in-place). It is a *stamper*, not an image mirror — the stamp is the product. See [Architecture](../explanation/architecture.md).

### gc

`knock gc` garbage-collects superseded scan-result referrers across the registry roster, keeping the N newest per `(tool, format)` pair that are older than a configurable grace window. See [GC scan referrers](../how-to/gc-scan-referrers.md).

### hardening

Rebuilding an image through declarative transforms — injecting an internal CA bundle, rewriting package sources to an internal mirror, setting a timezone — so it meets org policy before placement. Any policy that declares a `transform` triggers the rebuild path instead of the copy path. See [Rebuild and harden](../how-to/rebuild-and-harden.md).

### in-toto

The attestation framework whose statement format knock signs (as DSSE envelopes) to carry transform, scan, and SBOM provenance alongside placed images. knock signs in-toto statements via cosign rather than authoring its own envelope format. See [Attestations](../explanation/attestations.md).

### MirrorPolicy

The declarative YAML artifact that is knock's product policy: an upstream source, a tag selection rule, an optional transform, and one or more destinations. Everything knock places is driven by a MirrorPolicy. See [MirrorPolicy schema](schemas/mirror-policy.md).

### OCI referrer

An artifact attached to an image digest via the OCI referrers API — SBOM documents, cosign signatures, scan reports, pending-deletion marks. Referrers are keyed to the digest, not the tag, so they survive retagging and alias updates but do not replicate through tools that only handle manifests. See [Package-level SBOM](../explanation/sbom.md).

### plan

The `ReconcilePlan` document: every import, update and rebuild a reconcile run would perform, each with the source digest to evaluate. `knock reconcile --plan-out` writes it. An orchestrator removes the entries it refuses, and may add a [remediation](#remediation) order to one it keeps. `knock reconcile --apply-plan` then applies only what the plan still names, for the same source digest. See [Gate between plan and apply](examples/gate.md).

### promote

`knock promote` places the images held in [staging](#staging) that the orchestrator accepted. It copies each one by digest with its referrers, checks that they arrived, then writes the destination tag and the aliases. See [Gate between plan and apply](examples/gate.md#judging-what-a-rebuild-produced).

### provenance

The standardized, portable stamp knock writes on every placed image: OCI-standard annotation keys (`org.opencontainers.image.revision`, `.base.name`, `.base.digest`, `.created`) plus `io.knock.*` facts — artifact type, policy/import/variant identity, owners (Backstage entity-ref strings), and transform lineage. No location fact is ever stamped; the same digest can live in many registries. See [Architecture](../explanation/architecture.md).

### rebuild path

Placement of an image that knock rebuilds through BuildKit, then stamps and gives an SBOM referrer. Two things trigger it: a [transform](#transform) declared in the policy, or a [remediation](#remediation) order on the image's entry in an approved [plan](#plan), even when the policy only copies. When both apply, the transform steps run first. Contrast with the [copy path](#copy-path). See [Rebuild and harden](../how-to/rebuild-and-harden.md).

### reconcile

`knock reconcile` is the core placement loop: given a MirrorPolicy, it selects the matching tags upstream, copies or rebuilds each one, writes the provenance stamp, attaches an SBOM referrer, retags aliases, and removes tags that have fallen out of selection. See [Getting started](../tutorials/getting-started.md).

### remediation

The repair of one image, on order. The policy declares the steps under `remediate:`, which accepts `rewritePackageSources`, `upgradePackages` and `setUser`. They do nothing until an orchestrator adds `remediate: {epoch}` to the image's entry in the [plan](#plan). knock then rebuilds that image only, and holds it in [staging](#staging) for its own verdict. Without a staging registry, the operation is withheld. See [Repair rebuild](examples/repaired.md).

### retention (archive)

Capping valid, in-selection tags via the `archive: {keep, olderThanDays}` policy field: knock keeps the N most-recently-imported tags and marks the older surplus pending-deletion. Retention always uses the `mark` deletion mode — it never hard-deletes — so a usage oracle can veto reaping of in-use images. See [Deletion and retention](../explanation/deletion-and-retention.md).

### SBOM

A package-level Software Bill of Materials generated by syft on every placed image (SPDX and/or CycloneDX format) and attached as an OCI referrer. The SBOM is the package inventory that makes blast-radius queries possible. See [Package-level SBOM](../explanation/sbom.md).

### SLSA

Supply-chain Levels for Software Artifacts. On the rebuild path, BuildKit emits a `slsa.dev/provenance/v1` attestation recording the build inputs; knock signs and attaches it as an OCI referrer alongside the image. See [Attestations](../explanation/attestations.md).

### stamp

The act of writing provenance annotations — and attaching SBOM and attestation referrers — onto a placed image. The stamp is what makes an image traceable and its blast-radius queryable. "The label is the product." See [Architecture](../explanation/architecture.md).

### staging

The registry where knock holds a rebuilt image until it has its own verdict, named by `--stage-to`. It holds a remediated image, and one whose transform alters behavior. Copies and the other rebuilds are placed directly. [`knock promote`](#promote) places what was accepted. Consumers must not be able to pull from it. `uske` calls it *transit*. See [Gate between plan and apply](examples/gate.md#judging-what-a-rebuild-produced).

### transform

A declarative hardening step that a MirrorPolicy lists under `transform:`, applied to every image the import rebuilds. Declaring one switches the import from the copy path to the [rebuild path](#rebuild-path), and the provenance stamp records it. `transform:` accepts `injectCA`, `rewritePackageSources`, `setTimezone`, `dropSetuid`, `setHealthcheck`, `setLabels`, `setUser` and `removePackages`. The last two alter behavior. `upgradePackages` is refused there: it is a [remediation](#remediation) step. See [Composable hardening transforms](../explanation/features.md#composable-hardening-transforms).

### usage oracle

An external command configured via `KNOCK_USAGE_ORACLE_CMD` that `knock purge` consults before reaping a marked tag. The oracle answers "was this image's content seen in production recently?" — if yes, knock skips the deletion, protecting live workloads from being pulled from under active deployments. See [Purge unused tags](../how-to/purge-unused-tags.md).

### verdict

What regis says of one image, by digest, against one playbook: the tier reached, the result of each rule and the conclusion (`accepted`, `refused` or `inconclusive`). knock judges nothing: it signs only what the report concludes ([ADR 0077](../architecture/decisions/0077-sign-only-what-the-report-concludes.md)). At admission it signs an attestation of the verdict, a SLSA Verification Summary Attestation that says `PASSED`, and only on a report that concludes `accepted`. When an orchestrator judges a placed image again, `knock sign-verdicts` signs another one, `FAILED` on a report that concludes `refused`, or `PASSED` on one that concludes `accepted` if the image was [admitted](#admission), and the last one signed holds ([ADR 0075](../architecture/decisions/0075-the-last-verdict-signed-wins.md)). `knock attach --fail-on` signs the same type of attestation for a severity threshold, which is not a verdict: `knock verify` reads it as `scan-threshold`. See [The admission verdict](../explanation/attestations.md#the-admission-verdict).
