# Context and Scope

The landscape and the context, from the LikeC4 model in [`../model/`](../model/).

## Landscape

knock in its enterprise context, all the way to incident-time blast-radius. This carries the product thesis: the provenance *stamp* is read downstream by the observability / CMDB stack — knock never calls it, the coupling is the data.

<!-- likec4:landscape -->
```mermaid
---
title: "Landscape"
---
graph TB
  PlatformEng@{ shape: rectangle, label: "Platform / Security Engineer" }
  ProductTeam@{ shape: rectangle, label: "Product / Application Team" }
  IncidentResponder@{ shape: rectangle, label: "Incident Responder (SRE / Security)" }
  UpstreamScanner@{ shape: rectangle, label: "Upstream Scanner" }
  Argocd@{ shape: rectangle, label: "ArgoCD" }
  Reaper@{ shape: rectangle, label: "Deletion reaper (external)" }
  Observability@{ shape: rectangle, label: "Observability / CMDB" }
  Knock@{ shape: rectangle, label: "knock" }
  RedisBroker@{ shape: rectangle, label: "Redis (Streams)" }
  SourceRegistries@{ shape: rectangle, label: "Source Registries" }
  SourceRepositories@{ shape: rectangle, label: "Source Repositories (git)" }
  DestRegistries@{ shape: rectangle, label: "Destination Registries" }
  Buildkit@{ shape: rectangle, label: "BuildKit" }
  UsageOracle@{ shape: rectangle, label: "Usage oracle / observability" }
  OtelCollector@{ shape: rectangle, label: "OpenTelemetry collector" }
  SigningService@{ shape: rectangle, label: "Signing / Key service" }
  TransparencyLog@{ shape: rectangle, label: "Transparency log (Rekor)" }
  PackageMirror@{ shape: rectangle, label: "Internal Package Mirror" }
  PlatformEng -. "`Configures the hardening
policy + registry roster, runs
/ schedules reconcile [CLI]`" .-> Knock
  ProductTeam -. "`Declares its imports as
MirrorPolicy files [YAML]`" .-> Knock
  ProductTeam -. "`Pulls the hardened
images [docker pull (OCI)]`" .-> DestRegistries
  IncidentResponder -. "`Queries blast-radius (at
CVE time) [Query UI]`" .-> Observability
  Knock -. "`Enqueues placed-image digests;
scan workers claim reservations
(knock-oci[scan] optional)
[redis-py 8 / RESP3 Streams]`" .-> RedisBroker
  Knock -. "`Lists tags, inspects digests,
copies images [regctl]`" .-> SourceRegistries
  Knock -. "`Resolves a ref to a commit; fetches
the tree at that revision [git]`" .-> SourceRepositories
  Knock -. "`Reads mirror state;
copies, stamps, retags,
deletes [regctl (dist-spec)]`" .-> DestRegistries
  Knock -. "`Submits the hardening
rebuild (internal CA trust,
package mirror) [buildctl]`" .-> Buildkit
  Knock -. "`Queries prod usage at purge
time (knock purge) [subprocess
(KNOCK_USAGE_ORACLE_CMD)]`" .-> UsageOracle
  Knock -. "`Sends spans (optional;
no endpoint => nothing)
[OTLP over HTTP]`" .-> OtelCollector
  Knock -. "`Signs in-toto attestations
(DSSE) [cosign]`" .-> SigningService
  Knock -. "`Records the signature (optional;
blank => skipped) [cosign / rekor]`" .-> TransparencyLog
  UpstreamScanner -. "`Produces scan reports
ingested by [SARIF / file]`" .-> Knock
  Argocd -. "`Syncs the install manifests
from git into the cluster (App-
of-Apps reference) [GitOps]`" .-> Knock
  Observability -. "`Reads provenance stamps
on images [scan / API]`" .-> DestRegistries
  Reaper -. "`Discovers pending-deletion
referrers, verifies usage,
purges [OCI referrers API]`" .-> DestRegistries
  Buildkit -. "`Pulls packages during the
hardening rebuild [apt / apk]`" .-> PackageMirror
  classDef slate fill:#64748b,stroke:#475569,color:#f8fafc
  class PlatformEng,ProductTeam,IncidentResponder slate
  classDef gray fill:#737373,stroke:#525252,color:#fafafa
  class UpstreamScanner,Argocd,RedisBroker,SourceRegistries,SourceRepositories,DestRegistries,Buildkit,UsageOracle,SigningService,PackageMirror gray
  classDef green fill:#428a4f,stroke:#2d5d39,color:#f8fafc
  class Reaper,Observability,OtelCollector,TransparencyLog green
  classDef primary fill:#3b82f6,stroke:#2563eb,color:#eff6ff
  class Knock primary
  linkStyle 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17 stroke:#8D8D8D,stroke-dasharray:8 4
```
<!-- /likec4:landscape -->

## Context

knock and the systems it integrates with directly (source registries, destination registries, BuildKit, and the internal package mirror the hardening rebuild pulls from).

<!-- likec4:context -->
```mermaid
---
title: "Context"
---
graph TB
  PlatformEng@{ shape: rectangle, label: "Platform / Security Engineer" }
  ProductTeam@{ shape: rectangle, label: "Product / Application Team" }
  UpstreamScanner@{ shape: rectangle, label: "Upstream Scanner" }
  Argocd@{ shape: rectangle, label: "ArgoCD" }
  Knock@{ shape: rectangle, label: "knock" }
  RedisBroker@{ shape: rectangle, label: "Redis (Streams)" }
  SourceRegistries@{ shape: rectangle, label: "Source Registries" }
  SourceRepositories@{ shape: rectangle, label: "Source Repositories (git)" }
  DestRegistries@{ shape: rectangle, label: "Destination Registries" }
  Buildkit@{ shape: rectangle, label: "BuildKit" }
  UsageOracle@{ shape: rectangle, label: "Usage oracle / observability" }
  OtelCollector@{ shape: rectangle, label: "OpenTelemetry collector" }
  SigningService@{ shape: rectangle, label: "Signing / Key service" }
  TransparencyLog@{ shape: rectangle, label: "Transparency log (Rekor)" }
  PlatformEng -. "`Configures the hardening
policy + registry roster, runs
/ schedules reconcile [CLI]`" .-> Knock
  ProductTeam -. "`Declares its imports as
MirrorPolicy files [YAML]`" .-> Knock
  UpstreamScanner -. "`Produces scan reports
ingested by [SARIF / file]`" .-> Knock
  Argocd -. "`Syncs the install manifests
from git into the cluster (App-
of-Apps reference) [GitOps]`" .-> Knock
  Knock -. "`Enqueues placed-image digests;
scan workers claim reservations
(knock-oci[scan] optional)
[redis-py 8 / RESP3 Streams]`" .-> RedisBroker
  Knock -. "`Lists tags, inspects digests,
copies images [regctl]`" .-> SourceRegistries
  Knock -. "`Resolves a ref to a commit; fetches
the tree at that revision [git]`" .-> SourceRepositories
  Knock -. "`Reads mirror state;
copies, stamps, retags,
deletes [regctl (dist-spec)]`" .-> DestRegistries
  Knock -. "`Submits the hardening
rebuild (internal CA trust,
package mirror) [buildctl]`" .-> Buildkit
  Knock -. "`Queries prod usage at purge
time (knock purge) [subprocess
(KNOCK_USAGE_ORACLE_CMD)]`" .-> UsageOracle
  Knock -. "`Sends spans (optional;
no endpoint => nothing)
[OTLP over HTTP]`" .-> OtelCollector
  Knock -. "`Signs in-toto attestations
(DSSE) [cosign]`" .-> SigningService
  Knock -. "`Records the signature (optional;
blank => skipped) [cosign / rekor]`" .-> TransparencyLog
  ProductTeam -. "`Pulls the hardened
images [docker pull (OCI)]`" .-> DestRegistries
  classDef slate fill:#64748b,stroke:#475569,color:#f8fafc
  class PlatformEng,ProductTeam slate
  classDef gray fill:#737373,stroke:#525252,color:#fafafa
  class UpstreamScanner,Argocd,RedisBroker,SourceRegistries,SourceRepositories,DestRegistries,Buildkit,UsageOracle,SigningService gray
  classDef primary fill:#3b82f6,stroke:#2563eb,color:#eff6ff
  class Knock primary
  classDef green fill:#428a4f,stroke:#2d5d39,color:#f8fafc
  class OtelCollector,TransparencyLog green
  linkStyle 0,1,2,3,4,5,6,7,8,9,10,11,12,13 stroke:#8D8D8D,stroke-dasharray:8 4
```
<!-- /likec4:context -->

The **Upstream Scanner** system (CI pipeline, registry-native scanner, or scan service) is
modelled as an external producer: it generates the scan report and hands it to knock via
`knock attach`. The relationship is explicitly scanner → knock (ingest-only); knock never
calls or discovers the scanner, keeping the coupling to a file hand-off at the boundary.
The knock→Signing service edge (introduced for the rebuild path in #49) now also covers
`knock attach --fail-on` signing its verdict (`https://slsa.dev/verification_summary/v1`) — no new
model element; the same Signing service and Transparency log systems are reused.
