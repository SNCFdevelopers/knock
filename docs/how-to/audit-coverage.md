# Audit coverage

Once images are flowing through knock, **`knock audit`** answers the coverage-gate question:
*which images in the registry do NOT carry knock's provenance stamp?* It walks the configured
registries (or a single `--registry NAME`), reads each image's annotations, and reports each as
covered or uncovered — the blind-spot report that makes the front door verifiable.

```bash
# after a reconcile, against the local registry:2 from Getting started
uv run knock audit
# UNCOVERED localhost:5001/demo/other-image:latest
# audit  scanned=13 covered=12 uncovered=1 errored=0 repositories=4 repositories_without_images=0
```

It is **read-only** (never deletes or stamps) and **report-only by default**: gaps do not change the
exit code. A read error does: the exit code is then non-zero, with or without a gate. For a CI gate,
pass `--fail-on-uncovered` to exit non-zero when any image lacks the stamp:

```bash
uv run knock audit --fail-on-uncovered    # exit 1 if uncovered > 0
```

An image counts as covered when it carries the knock lineage annotation (`io.knock.policy`, or
the OCI `org.opencontainers.image.base.digest` when `KNOCK_LABEL_PREFIX` is empty). That
`base.digest` fallback only applies to image-derived artifacts; a source-derived artifact (e.g.
a git-ingested skill) has no base image, so it requires a non-empty `KNOCK_LABEL_PREFIX` to be
stamped at all. `KNOCK_LOG_FORMAT=json` emits the full structured `CoverageReport`, a
versioned document (`apiVersion: knock.io/v1alpha1`) whose contract is the published
[coverage-report schema](../reference/schemas/coverage-report.md).

## Images admitted in place

An image that [`knock admit`](admit-in-place.md) admitted carries no stamp, so it reads as
`UNCOVERED`. Add `--in-place` to tell it from a gap:

```bash
uv run knock audit --in-place
# IN-PLACE  localhost:5001/apps/web:1.0
# audit  scanned=13 covered=11 uncovered=2 admitted_in_place=1 errored=0 repositories=4 repositories_without_images=0
```

For each unstamped image that carries an attestation, knock verifies the admission signature and the
signed statement that it did not place the image. This needs `KNOCK_ATTEST_SIGNER`, and the admission
key or its public half. `uncovered` still counts these images, and `--fail-on-uncovered` no longer
fails on them.

## The trustworthiness tier

For the trustworthiness tier, add `--signed`: for each *stamped* image it also probes for a
signed attestation referrer (a present cosign bundle ⇒ signed; no pull-and-verify), distinguishing
*signed* from *merely stamped*:

```bash
uv run knock audit --signed
# UNSIGNED  localhost:5001/demo/legacy-image:latest
# audit  scanned=13 covered=12 uncovered=1 signed=11 unsigned=1 errored=0 repositories=4 repositories_without_images=0
```

As a CI gate, `--fail-on-unsigned` exits non-zero when any stamped image is unsigned (it implies
`--signed`):

```bash
uv run knock audit --fail-on-unsigned    # exit 1 if unsigned > 0
```

## The SBOM tier

For the SBOM tier, add `--sbom`: for each *stamped* image it also probes for a package SBOM
referrer (a present SPDX or CycloneDX referrer ⇒ with SBOM; no content verification), distinguishing
*with SBOM* from *merely stamped*. In the JSON report, `sbom_formats` names which formats were
found (e.g. `["cyclonedx-json", "spdx-json"]`):

```bash
uv run knock audit --sbom
# NO-SBOM  localhost:5001/demo/legacy-image:latest
# audit  scanned=13 covered=12 uncovered=1 with_sbom=11 without_sbom=1 errored=0 repositories=4 repositories_without_images=0
```

`--sbom` is observational only (no `--fail-on-no-sbom` gate exists). It can be combined with
`--signed` to check both tiers in a single pass:

```bash
uv run knock audit --signed --sbom
```

## Audit a large registry

Split the audit into shards and run them as one Indexed Job. Each shard audits the repositories it
owns and passes or fails alone. The other shards continue when one fails, and the Job then fails.

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: knock-audit
  namespace: knock
spec:
  schedule: "15 22 * * *" # not on the hour: knock-reconcile starts then; see below
  concurrencyPolicy: Forbid
  jobTemplate:
    spec:
      completionMode: Indexed
      completions: 20 # must equal --shard-count
      parallelism: 20 # lower it to reduce the load on the registry
      backoffLimitPerIndex: 0 # one failed shard does not stop the others
      template:
        spec:
          restartPolicy: Never
          containers:
            - name: knock
              image: ghcr.io/sncfdevelopers/knock:<version>
              command: ["/bin/sh", "-c"]
              args:
                - exec knock audit --fail-on-uncovered --concurrency 8
                  --shard-index "$JOB_COMPLETION_INDEX" --shard-count 20
              env:
                - { name: REGCTL_CONFIG, value: /tmp/.regctl/config.json }
              envFrom:
                - configMapRef: { name: knock-config }
                - secretRef: { name: knock-registries-readonly }
              volumeMounts:
                - { name: work, mountPath: /tmp }
          volumes:
            - { name: work, emptyDir: {} }
```

`knock-config` is the ConfigMap of the [reference deployment](reference-deployment.md). Create the
`knock-registries-readonly` Secret yourself: it holds `KNOCK_REGISTRIES`, with a read-only account.
Copy the service account, security context and resources from
[`cronjob-gc.yaml`](../../deploy/base/cronjob-gc.yaml). `backoffLimitPerIndex` needs Kubernetes 1.29
or later.

- **`completions` must equal `--shard-count`.** A shard that never runs cannot report itself, and
  the others stay green.
- **Use a read-only account that can list the whole catalog**, not the one `reconcile` pushes with.
  knock cannot tell that a registry hid repositories from its account.
- **Compare the counts over all the shards.** They are on the last line of each log, which starts
  with `audit`. Add up `repositories` and check it against the number of repositories you expect. Then
  compare it with the sum of `repositories_without_images`: when the catalog names a repository but
  the tag listing does not know it, it shows only there. One shard cannot judge this alone.
- **Run it away from `purge`, `gc` and the registry's retention jobs.** A tag deleted during the
  walk fails the audit.
- **Suspend `knock-reconcile` during the audit.** It runs every hour. It deletes tags, unless
  `deletionMode` is `mark`, and it publishes a tag before it stamps it, so a fresh image can read as
  `UNCOVERED`. Set `suspend: true` on its CronJob, in Git if Argo CD manages it, and let a running
  Job finish. Or keep it running, start the audit at about minute 15 as here, and accept that you may
  have to rerun a shard.
- **Start small.** Every read opens its own connection and authenticates, and this example makes up
  to 160 reads at once. Run `knock audit --limit 1000 --concurrency 4`, watch the registry, then
  raise the concurrency and the number of shards in steps.

To resume, run the same command with the index of the failed shard and the same `--shard-count`. The
Job lists the failed indexes in `.status.failedIndexes`.

## Audit one project

Name the repositories to audit, or a namespace, instead of walking the whole registry.

```bash
# Three repositories, without reading the catalog:
knock audit --registry harbor --repository acme/app --repository acme/worker --signed --sbom

# Every repository of one namespace (reads the catalog):
knock audit --registry harbor --repository-prefix acme --sbom
```

- **`--repository` does not read the catalog.** It lists the tags of each named repository
  directly. An account limited to one project, which can read its own repositories but not the
  registry catalog (Harbor reserves the catalog to system administrators), can audit its project
  this way. Give the path without the registry host. With several registries configured, pick one
  with `--registry`.
- **`--repository-prefix` reads the catalog**, so it needs the account the whole-registry audit
  needs. It keeps `acme/app` and not `acme-two/app`.
- The two options cannot be combined. Both compose with shards and with a `--fail-on` gate. A named
  repository that cannot be read is reported in `repository_errors` and the others are still
  audited. A gate refuses a prefix that matches no repository.
- The JSON report records the perimeter in `perimeter`, so that a report of one project cannot be
  taken for the whole registry. It is null for a whole-registry audit.

## When the audit fails

- **A read failed twice.** knock attempts each image and each tag listing twice. One that still fails has
  an `ERROR` line with its name. The rest is still audited.
- **The catalog could not be read completely.** knock attempts it twice too, the second time from its
  first page. Then the command stops without a report.
- **A `--fail-on` gate has nothing to check.** No registry is configured, a registry lists no
  repository, or an audit without shards finds no image.
- **The options are refused.** A `--fail-on` gate does not accept `--limit`, and a `--shard-count`
  above 1 needs `--shard-index`.

With `KNOCK_LOG_FORMAT=json`, the totals are in `counts` and the errors in `outcomes[].error` and
`repository_errors`.

## What a green audit proves

It finds tagged images that bypassed knock by mistake. The audit reads tags only: an image pushed by
digest, without a tag, does not appear in the report.

A green audit does not resist someone who can push to the registry: the stamp is an annotation
anyone can write, and `--signed` checks that a signed attestation is present, not that it is valid. To
check the signature of one image that an `admit: true` policy placed, use [`knock verify --require image-signature`](verify-gate.md).
