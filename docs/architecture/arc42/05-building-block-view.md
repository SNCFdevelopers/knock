# Building Block View

## Architecture — hexagonal (ports & adapters)

knock is a hexagonal Python application. The layering is load-bearing: it is what keeps the
business logic pure and 100 % unit-testable with in-memory fakes, and the I/O
integration-testable in isolation.

<!-- likec4:hexagon -->
```mermaid
---
title: "Hexagon"
---
graph TB
  PlatformEng@{ shape: rectangle, label: "Platform / Security Engineer" }
  ProductTeam@{ shape: rectangle, label: "Product / Application Team" }
  KnockKnockCliLayCli@{ shape: rectangle, label: "cli (driving side)" }
  KnockKnockCliLayUc@{ shape: rectangle, label: "use cases (application)" }
  KnockKnockCliLayAdapters@{ shape: rectangle, label: "adapters (driven side)" }
  KnockKnockCliConfig@{ shape: rectangle, label: "config (Pydantic Settings)" }
  KnockKnockCliLayDomain@{ shape: rectangle, label: "domain (pure core)" }
  KnockKnockCliLayPorts@{ shape: rectangle, label: "ports (boundary)" }
  SourceRegistries@{ shape: rectangle, label: "Source Registries" }
  DestRegistries@{ shape: rectangle, label: "Destination Registries" }
  Buildkit@{ shape: rectangle, label: "BuildKit" }
  UsageOracle@{ shape: rectangle, label: "Usage oracle / observability" }
  OtelCollector@{ shape: rectangle, label: "OpenTelemetry collector" }
  SigningService@{ shape: rectangle, label: "Signing / Key service" }
  TransparencyLog@{ shape: rectangle, label: "Transparency log (Rekor)" }
  RedisBroker@{ shape: rectangle, label: "Redis (Streams)" }
  KnockKnockCliLayCli -. "`Invokes use cases [Python]`" .-> KnockKnockCliLayUc
  KnockKnockCliLayUc -. "`Orchestrates pure logic [Python]`" .-> KnockKnockCliLayDomain
  KnockKnockCliLayUc -. "`Depends on [Protocol]`" .-> KnockKnockCliLayPorts
  KnockKnockCliLayCli -. "`Wires (composition root) [DI]`" .-> KnockKnockCliLayAdapters
  KnockKnockCliLayAdapters -. "`Implement [Protocol]`" .-> KnockKnockCliLayPorts
  KnockKnockCliLayCli -. "`Reads settings [Pydantic Settings]`" .-> KnockKnockCliConfig
  PlatformEng -. "`Runs / schedules reconcile [CLI]`" .-> KnockKnockCliLayCli
  ProductTeam -. "`Provides MirrorPolicy files [YAML]`" .-> KnockKnockCliLayCli
  KnockKnockCliLayAdapters -. "`Lists, inspects, copies
images [regctl]`" .-> SourceRegistries
  KnockKnockCliLayAdapters -. "`Copies, stamps,
retags, deletes [regctl]`" .-> DestRegistries
  ProductTeam -. "`Pulls the hardened
images [docker pull (OCI)]`" .-> DestRegistries
  KnockKnockCliLayAdapters -. "`Submits the hardening
rebuild [buildctl]`" .-> Buildkit
  KnockKnockCliLayAdapters -. "`Queries prod usage
(purge) [subprocess]`" .-> UsageOracle
  KnockKnockCliLayAdapters -. "`Sends spans (optional)
[OTLP over HTTP]`" .-> OtelCollector
  KnockKnockCliLayAdapters -. "`Signs attestations [cosign]`" .-> SigningService
  KnockKnockCliLayAdapters -. "`Records the signature
(optional) [cosign]`" .-> TransparencyLog
  KnockKnockCliLayAdapters -. "`Enqueues / claims scan
reservations (knock-oci[scan]
optional) [redis-py 8]`" .-> RedisBroker
  classDef slate fill:#64748b,stroke:#475569,color:#f8fafc
  class PlatformEng,ProductTeam slate
  classDef sky fill:#0284c7,stroke:#0369a1,color:#f0f9ff
  class KnockKnockCliLayCli,KnockKnockCliLayUc,KnockKnockCliLayAdapters,KnockKnockCliLayDomain,KnockKnockCliLayPorts sky
  classDef muted fill:#64748b,stroke:#475569,color:#f8fafc
  class KnockKnockCliConfig muted
  classDef gray fill:#737373,stroke:#525252,color:#fafafa
  class SourceRegistries,DestRegistries,Buildkit,UsageOracle,SigningService,RedisBroker gray
  classDef green fill:#428a4f,stroke:#2d5d39,color:#f8fafc
  class OtelCollector,TransparencyLog green
  linkStyle 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16 stroke:#8D8D8D,stroke-dasharray:8 4
```
<!-- /likec4:hexagon -->

The dependency inversion is the load-bearing part: **`use_cases/` and `adapters/` both point at
`ports/`** — the application orchestrates against the Protocol seams, the driven adapters implement
them, and nothing flows the other way (no layer ever imports `adapters/` except the `_di`
composition root).

### Golden rules

1. **`domain/` is pure.** No `httpx`, no `subprocess`, no `os.environ`, no clock, no file I/O.
   Pure functions on dataclasses / Pydantic models; "now" arrives as a `datetime` parameter.
   Coverage ≥ 90 %.
2. **`ports/` are `typing.Protocol` interfaces**, each with a frozen-dataclass data model
   alongside it. They never import adapters.
3. **`use_cases/` receive ports by injection** and orchestrate domain + ports. They never import
   adapters directly.
4. **`adapters/` hold all I/O.** Today every adapter shells out via `subprocess` (`regctl`,
   `buildctl`) or uses the stdlib (clock, structlog) — there is no HTTP client in the current set.
   Binaries are resolved lazily, on first call.
5. **`cli/` is thin** — parse args, build the composition root (`_di.py`), call the use case, map
   exceptions to exit codes.
6. **Only `config.py` reads `os.environ`** (Pydantic Settings, all `KNOCK_*`). Everything else
   takes config as an explicit parameter.

Adding a new external dependency always follows the same pattern: **port (Protocol + dataclass) →
fake (`tests/fakes/`) → adapter (`adapters/`) → wire into `cli/_di.py`**.

## Container

knock is a single deployable unit: the `knock` CLI (the reconcile engine; the runtime image bundles `regctl` + `buildctl`). This view draws the system boundary around that one container and the external systems it drives.

<!-- likec4:container -->
```mermaid
---
title: "Container"
---
graph TB
  PlatformEng@{ shape: rectangle, label: "Platform / Security Engineer" }
  ProductTeam@{ shape: rectangle, label: "Product / Application Team" }
  UpstreamScanner@{ shape: rectangle, label: "Upstream Scanner" }
  subgraph Knock["`knock`"]
    Knock.KnockCli@{ shape: rectangle, label: "knock CLI" }
  end
  RedisBroker@{ shape: rectangle, label: "Redis (Streams)" }
  SourceRegistries@{ shape: rectangle, label: "Source Registries" }
  SourceRepositories@{ shape: rectangle, label: "Source Repositories (git)" }
  DestRegistries@{ shape: rectangle, label: "Destination Registries" }
  Buildkit@{ shape: rectangle, label: "BuildKit" }
  UsageOracle@{ shape: rectangle, label: "Usage oracle / observability" }
  OtelCollector@{ shape: rectangle, label: "OpenTelemetry collector" }
  SigningService@{ shape: rectangle, label: "Signing / Key service" }
  TransparencyLog@{ shape: rectangle, label: "Transparency log (Rekor)" }
  PlatformEng -. "`[...]`" .-> Knock.KnockCli
  ProductTeam -. "`Provides MirrorPolicy files [YAML]`" .-> Knock.KnockCli
  UpstreamScanner -. "`Provides scan reports [SARIF / file]`" .-> Knock.KnockCli
  Knock.KnockCli -. "`[...]`" .-> RedisBroker
  Knock.KnockCli -. "`[...]`" .-> SourceRegistries
  Knock.KnockCli -. "`[...]`" .-> SourceRepositories
  Knock.KnockCli -. "`[...]`" .-> DestRegistries
  Knock.KnockCli -. "`[...]`" .-> Buildkit
  Knock.KnockCli -. "`[...]`" .-> UsageOracle
  Knock.KnockCli -. "`[...]`" .-> OtelCollector
  Knock.KnockCli -. "`[...]`" .-> SigningService
  Knock.KnockCli -. "`[...]`" .-> TransparencyLog
  ProductTeam -. "`Pulls the hardened
images [docker pull (OCI)]`" .-> DestRegistries
  classDef slate fill:#64748b,stroke:#475569,color:#f8fafc
  class PlatformEng,ProductTeam slate
  classDef gray fill:#737373,stroke:#525252,color:#fafafa
  class UpstreamScanner,RedisBroker,SourceRegistries,SourceRepositories,DestRegistries,Buildkit,UsageOracle,SigningService gray
  classDef blue fill:#3b82f6,stroke:#2563eb,color:#eff6ff
  class Knock.KnockCli blue
  classDef green fill:#428a4f,stroke:#2d5d39,color:#f8fafc
  class OtelCollector,TransparencyLog green
  linkStyle 0,1,2,3,4,5,6,7,8,9,10,11,12 stroke:#8D8D8D,stroke-dasharray:8 4
```
<!-- /likec4:container -->

## Component

The same hexagon fully exploded: every fine-grained component — the thin Typer **cli**, the **use cases** (loader + reconcile orchestrator + the `RunReport` contract), the pure **domain** (policy schema, planning pipeline, transform engine, provenance stamp), each **port** (`typing.Protocol` seam), and each **adapter** wired to its external system.

<!-- likec4:component -->
```mermaid
---
title: "Component"
---
graph TB
  PlatformEng@{ shape: rectangle, label: "Platform / Security Engineer" }
  ProductTeam@{ shape: rectangle, label: "Product / Application Team" }
  UpstreamScanner@{ shape: rectangle, label: "Upstream Scanner" }
  subgraph KnockKnockCli["`knock CLI`"]
    KnockKnockCli.CliMain@{ shape: rectangle, label: "main (Typer)" }
    KnockKnockCli.UcReconcileRegistry@{ shape: rectangle, label: "reconcile_registry (Python)" }
    KnockKnockCli.UcReconcileGit@{ shape: rectangle, label: "reconcile_git (Python)" }
    KnockKnockCli.CliReconcile@{ shape: rectangle, label: "reconcile (Typer)" }
    KnockKnockCli.CliPurge@{ shape: rectangle, label: "purge (Typer)" }
    KnockKnockCli.CliAudit@{ shape: rectangle, label: "audit (Typer)" }
    KnockKnockCli.CliAttach@{ shape: rectangle, label: "attach (Typer)" }
    KnockKnockCli.CliGc@{ shape: rectangle, label: "gc (Typer)" }
    KnockKnockCli.CliVerify@{ shape: rectangle, label: "verify (Typer)" }
    KnockKnockCli.CliAdmit@{ shape: rectangle, label: "admit (Typer)" }
    KnockKnockCli.CliSignVerdicts@{ shape: rectangle, label: "sign-verdicts (Typer)" }
    KnockKnockCli.CliScan@{ shape: rectangle, label: "scan (Typer)" }
    KnockKnockCli.DomTransform@{ shape: rectangle, label: "transform engine (Pure Python)" }
    KnockKnockCli.DomAttestation@{ shape: rectangle, label: "attestation predicate (Pure Python)" }
    KnockKnockCli.DomSbom@{ shape: rectangle, label: "SBOM facts (Pure Python)" }
    KnockKnockCli.UcIntake@{ shape: rectangle, label: "intake (Python)" }
    KnockKnockCli.CliRender@{ shape: rectangle, label: "render (Python)" }
    KnockKnockCli.UcLoader@{ shape: rectangle, label: "loader (Python)" }
    KnockKnockCli.UcReconcile@{ shape: rectangle, label: "reconcile_policies (Python)" }
    KnockKnockCli.UcPurge@{ shape: rectangle, label: "purge (use case) (Python)" }
    KnockKnockCli.UcAudit@{ shape: rectangle, label: "audit (use case) (Python)" }
    KnockKnockCli.UcGc@{ shape: rectangle, label: "gc (use case) (Python)" }
    KnockKnockCli.UcVerify@{ shape: rectangle, label: "verify (use case) (Python)" }
    KnockKnockCli.UcAdmit@{ shape: rectangle, label: "admit (use case) (Python)" }
    KnockKnockCli.UcSignVerdicts@{ shape: rectangle, label: "sign_verdicts (Python)" }
    KnockKnockCli.CliDi@{ shape: rectangle, label: "_di (Python)" }
    KnockKnockCli.UcScanWorker@{ shape: rectangle, label: "scan_worker (Python)" }
    KnockKnockCli.DomStamp@{ shape: rectangle, label: "provenance stamp (Pure Python)" }
    KnockKnockCli.DomPackaging@{ shape: rectangle, label: "packaging planner (Pure Python)" }
    KnockKnockCli.DomSchema@{ shape: rectangle, label: "policy schema (Pydantic)" }
    KnockKnockCli.UcPolicyPlanner@{ shape: rectangle, label: "policy_planner (typing.Protocol)" }
    KnockKnockCli.UcReport@{ shape: rectangle, label: "report (Pydantic)" }
    KnockKnockCli.DomPlanning@{ shape: rectangle, label: "planning pipeline (Pure Python)" }
    KnockKnockCli.DomCoverage@{ shape: rectangle, label: "coverage (Pure Python)" }
    KnockKnockCli.DomVerify@{ shape: rectangle, label: "verify logic (Pure Python)" }
    KnockKnockCli.UcPublisher@{ shape: rectangle, label: "publisher (Python)" }
    KnockKnockCli.AdRegctl@{ shape: rectangle, label: "RegctlAdapter (regctl)" }
    KnockKnockCli.AdBuildkit@{ shape: rectangle, label: "BuildkitAdapter (buildctl)" }
    KnockKnockCli.AdReporter@{ shape: rectangle, label: "StructlogReporter (structlog)" }
    KnockKnockCli.AdTracer@{ shape: rectangle, label: "OtelTracer (opentelemetry)" }
    KnockKnockCli.AdClock@{ shape: rectangle, label: "SystemClock (stdlib)" }
    KnockKnockCli.AdUsageOracle@{ shape: rectangle, label: "CommandUsageAdapter (subprocess)" }
    KnockKnockCli.AdCosign@{ shape: rectangle, label: "CosignAdapter (cosign)" }
    KnockKnockCli.AdSyft@{ shape: rectangle, label: "SyftAdapter (syft)" }
    KnockKnockCli.AdRedisStreams@{ shape: rectangle, label: "RedisStreamsAdapter (redis-py 8)" }
    KnockKnockCli.AdGit@{ shape: rectangle, label: "GitAdapter (git)" }
    KnockKnockCli.AdArchiver@{ shape: rectangle, label: "LocalArchiver (stdlib)" }
    KnockKnockCli.Config@{ shape: rectangle, label: "config (Pydantic Settings)" }
    KnockKnockCli.UcAttach@{ shape: rectangle, label: "attach (use case) (Python)" }
    KnockKnockCli.DomScanQueue@{ shape: rectangle, label: "scan queue logic (Pure Python)" }
    KnockKnockCli.PortBuilder@{ shape: rectangle, label: "ImageBuilderPort (typing.Protocol)" }
    KnockKnockCli.PortReporter@{ shape: rectangle, label: "Reporter (typing.Protocol)" }
    KnockKnockCli.PortTracer@{ shape: rectangle, label: "TracerPort (typing.Protocol)" }
    KnockKnockCli.PortUsageOracle@{ shape: rectangle, label: "UsageOraclePort (typing.Protocol)" }
    KnockKnockCli.PortAttestor@{ shape: rectangle, label: "AttestorPort (typing.Protocol)" }
    KnockKnockCli.PortSbomGenerator@{ shape: rectangle, label: "SbomGeneratorPort (typing.Protocol)" }
    KnockKnockCli.PortQueue@{ shape: rectangle, label: "QueuePort (typing.Protocol)" }
    KnockKnockCli.PortSource@{ shape: rectangle, label: "SourcePort (typing.Protocol)" }
    KnockKnockCli.PortArchiver@{ shape: rectangle, label: "ArchiverPort (typing.Protocol)" }
    KnockKnockCli.UcRegistrySession@{ shape: rectangle, label: "registry_session (Python)" }
    KnockKnockCli.DomScan@{ shape: rectangle, label: "scan ingestion (Pure Python)" }
    KnockKnockCli.PortClock@{ shape: rectangle, label: "ClockPort (typing.Protocol)" }
    KnockKnockCli.PortRegistry@{ shape: rectangle, label: "RegistryPort (typing.Protocol)" }
  end
  SourceRegistries@{ shape: rectangle, label: "Source Registries" }
  Buildkit@{ shape: rectangle, label: "BuildKit" }
  OtelCollector@{ shape: rectangle, label: "OpenTelemetry collector" }
  UsageOracle@{ shape: rectangle, label: "Usage oracle / observability" }
  SigningService@{ shape: rectangle, label: "Signing / Key service" }
  TransparencyLog@{ shape: rectangle, label: "Transparency log (Rekor)" }
  DestRegistries@{ shape: rectangle, label: "Destination Registries" }
  RedisBroker@{ shape: rectangle, label: "Redis (Streams)" }
  SourceRepositories@{ shape: rectangle, label: "Source Repositories (git)" }
  PlatformEng -. "`Configures policy + roster, runs
/ schedules reconcile [CLI]`" .-> KnockKnockCli.CliReconcile
  ProductTeam -. "`Provides MirrorPolicy files [YAML]`" .-> KnockKnockCli.UcLoader
  UpstreamScanner -. "`Provides scan reports [SARIF / file]`" .-> KnockKnockCli.UcAttach
  KnockKnockCli.CliMain -. "`Registers the command [Typer]`" .-> KnockKnockCli.CliReconcile
  KnockKnockCli.CliMain -. "`Registers the command [Typer]`" .-> KnockKnockCli.CliPurge
  KnockKnockCli.CliMain -. "`Registers the command [Typer]`" .-> KnockKnockCli.CliAudit
  KnockKnockCli.CliMain -. "`Registers the command [Typer]`" .-> KnockKnockCli.CliAttach
  KnockKnockCli.CliMain -. "`Registers the command [Typer]`" .-> KnockKnockCli.CliGc
  KnockKnockCli.CliMain -. "`Registers the command [Typer]`" .-> KnockKnockCli.CliVerify
  KnockKnockCli.CliMain -. "`Registers the command [Typer]`" .-> KnockKnockCli.CliAdmit
  KnockKnockCli.CliMain -. "`Registers the command [Typer]`" .-> KnockKnockCli.CliSignVerdicts
  KnockKnockCli.CliMain -. "`Registers the command group
(knock-oci[scan]) [Typer]`" .-> KnockKnockCli.CliScan
  KnockKnockCli.CliReconcile -. "`Renders the report [Python]`" .-> KnockKnockCli.CliRender
  KnockKnockCli.CliReconcile -. "`Builds the composition
root [Python]`" .-> KnockKnockCli.CliDi
  KnockKnockCli.CliReconcile -. "`Loads policies [Python]`" .-> KnockKnockCli.UcLoader
  KnockKnockCli.CliReconcile -. "`Runs reconciliation [Python]`" .-> KnockKnockCli.UcReconcile
  KnockKnockCli.CliReconcile -. "`Reads now() [Protocol]`" .-> KnockKnockCli.PortClock
  KnockKnockCli.CliPurge -. "`Builds the composition
root [Python]`" .-> KnockKnockCli.CliDi
  KnockKnockCli.CliPurge -. "`Runs the purge [Python]`" .-> KnockKnockCli.UcPurge
  KnockKnockCli.CliPurge -. "`Reads now() [Protocol]`" .-> KnockKnockCli.PortClock
  KnockKnockCli.CliAudit -. "`Builds the composition
root [Python]`" .-> KnockKnockCli.CliDi
  KnockKnockCli.CliAudit -. "`Runs the audit [Python]`" .-> KnockKnockCli.UcAudit
  KnockKnockCli.CliAttach -. "`Builds the composition
root [Python]`" .-> KnockKnockCli.CliDi
  KnockKnockCli.CliAttach -. "`Runs the ingest [Python]`" .-> KnockKnockCli.UcAttach
  KnockKnockCli.CliGc -. "`Builds the composition
root [Python]`" .-> KnockKnockCli.CliDi
  KnockKnockCli.CliGc -. "`Runs the gc [Python]`" .-> KnockKnockCli.UcGc
  KnockKnockCli.CliGc -. "`Reads now() [Protocol]`" .-> KnockKnockCli.PortClock
  KnockKnockCli.CliVerify -. "`Builds the composition
root [Python]`" .-> KnockKnockCli.CliDi
  KnockKnockCli.CliVerify -. "`Runs the gate evaluation [Python]`" .-> KnockKnockCli.UcVerify
  KnockKnockCli.CliVerify -. "`Reads now() [Protocol]`" .-> KnockKnockCli.PortClock
  KnockKnockCli.CliAdmit -. "`Builds the composition
root [Python]`" .-> KnockKnockCli.CliDi
  KnockKnockCli.CliAdmit -. "`Runs the admission [Python]`" .-> KnockKnockCli.UcAdmit
  KnockKnockCli.CliSignVerdicts -. "`Builds the composition
root [Python]`" .-> KnockKnockCli.CliDi
  KnockKnockCli.CliSignVerdicts -. "`Runs the signing [Python]`" .-> KnockKnockCli.UcSignVerdicts
  KnockKnockCli.CliScan -. "`Builds the composition
root [Python]`" .-> KnockKnockCli.CliDi
  KnockKnockCli.CliScan -. "`Runs reserve / attach
/ reaper [Python]`" .-> KnockKnockCli.UcScanWorker
  KnockKnockCli.CliScan -. "`Enqueues (enqueue sub-
command) [Protocol]`" .-> KnockKnockCli.PortQueue
  KnockKnockCli.CliDi -. "`Wires [DI]`" .-> KnockKnockCli.AdRegctl
  KnockKnockCli.CliDi -. "`Wires [DI]`" .-> KnockKnockCli.AdBuildkit
  KnockKnockCli.CliDi -. "`Wires [DI]`" .-> KnockKnockCli.AdReporter
  KnockKnockCli.CliDi -. "`Wires [DI]`" .-> KnockKnockCli.AdTracer
  KnockKnockCli.CliDi -. "`Wires [DI]`" .-> KnockKnockCli.AdClock
  KnockKnockCli.CliDi -. "`Wires [DI]`" .-> KnockKnockCli.AdUsageOracle
  KnockKnockCli.CliDi -. "`Wires [DI]`" .-> KnockKnockCli.AdCosign
  KnockKnockCli.CliDi -. "`Wires [DI]`" .-> KnockKnockCli.AdSyft
  KnockKnockCli.CliDi -. "`Wires (knock-oci[scan] only) [DI]`" .-> KnockKnockCli.AdRedisStreams
  KnockKnockCli.CliDi -. "`Wires [DI]`" .-> KnockKnockCli.AdGit
  KnockKnockCli.CliDi -. "`Wires [DI]`" .-> KnockKnockCli.AdArchiver
  KnockKnockCli.CliDi -. "`Reads KNOCK_* settings
[Pydantic Settings]`" .-> KnockKnockCli.Config
  KnockKnockCli.UcLoader -. "`Parses MirrorPolicy [Pydantic]`" .-> KnockKnockCli.DomSchema
  KnockKnockCli.UcReconcile -. "`Dispatches plan / apply
through [Protocol]`" .-> KnockKnockCli.UcPolicyPlanner
  KnockKnockCli.UcReconcile -. "`Builds the RunReport [Python]`" .-> KnockKnockCli.UcReport
  KnockKnockCli.UcReconcile -. "`Enforces the ownership
invariant, shards, and detects
dest-repo + alias collisions
across every planner [Python]`" .-> KnockKnockCli.DomPlanning
  KnockKnockCli.UcReconcile -. "`Uses [Protocol]`" .-> KnockKnockCli.PortReporter
  KnockKnockCli.UcReconcileRegistry -. "`Implements [Protocol]`" .-> KnockKnockCli.UcPolicyPlanner
  KnockKnockCli.UcReconcileGit -. "`Implements [Protocol]`" .-> KnockKnockCli.UcPolicyPlanner
  KnockKnockCli.UcReconcileRegistry -. "`Configures TLS/CA + login
per registry [Python]`" .-> KnockKnockCli.UcRegistrySession
  KnockKnockCli.UcReconcileRegistry -. "`Hands over each
landed image [Python]`" .-> KnockKnockCli.UcPublisher
  KnockKnockCli.UcReconcileRegistry -. "`Computes the import /
update / delete plan [Python]`" .-> KnockKnockCli.DomPlanning
  KnockKnockCli.UcReconcileRegistry -. "`Renders & versions
transforms [Python]`" .-> KnockKnockCli.DomTransform
  KnockKnockCli.UcReconcileRegistry -. "`Builds provenance
annotations [Python]`" .-> KnockKnockCli.DomStamp
  KnockKnockCli.UcReconcileRegistry -. "`Builds the transform Statement
(rebuild path) [Python]`" .-> KnockKnockCli.DomAttestation
  KnockKnockCli.UcReconcileRegistry -. "`Builds SBOM referrer annotations
(both paths) [Python]`" .-> KnockKnockCli.DomSbom
  KnockKnockCli.UcReconcileRegistry -. "`Uses [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcReconcileRegistry -. "`Uses [Protocol]`" .-> KnockKnockCli.PortBuilder
  KnockKnockCli.UcReconcileRegistry -. "`Uses [Protocol]`" .-> KnockKnockCli.PortReporter
  KnockKnockCli.UcReconcileRegistry -. "`Uses [Protocol]`" .-> KnockKnockCli.PortTracer
  KnockKnockCli.UcReconcileRegistry -. "`Signs the transform + SBOM
predicates (both paths) [Protocol]`" .-> KnockKnockCli.PortAttestor
  KnockKnockCli.UcReconcileRegistry -. "`Generates SBOM(s) after placing
each image (both paths) [Protocol]`" .-> KnockKnockCli.PortSbomGenerator
  KnockKnockCli.UcReconcileGit -. "`Places one revision (passes
the planned revision as
expected_revision) [Python]`" .-> KnockKnockCli.UcIntake
  KnockKnockCli.UcReconcileGit -. "`Configures TLS/CA + login
per registry [Python]`" .-> KnockKnockCli.UcRegistrySession
  KnockKnockCli.UcReconcileGit -. "`Lists the destination’s tags; reads
the alias stamp; copies the alias
onto the revision tag [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcReconcileGit -. "`Uses [Protocol]`" .-> KnockKnockCli.PortReporter
  KnockKnockCli.UcReconcileGit -. "`Uses [Protocol]`" .-> KnockKnockCli.PortTracer
  KnockKnockCli.UcReconcileGit -. "`resolve(): the plan-phase
read that keeps --dry-run
from cloning [Protocol]`" .-> KnockKnockCli.PortSource
  KnockKnockCli.UcIntake -. "`Builds the base-less
source-derived provenance
annotations [Python]`" .-> KnockKnockCli.DomStamp
  KnockKnockCli.UcIntake -. "`Plans the archive; refuses an
unsafe or oversized tree [Python]`" .-> KnockKnockCli.DomPackaging
  KnockKnockCli.UcIntake -. "`put_artifact: pushes the
stamped OCI artifact [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcIntake -. "`fetch(): materialises the
tree at the ref [Protocol]`" .-> KnockKnockCli.PortSource
  KnockKnockCli.UcIntake -. "`Walks the tree and writes the
reproducible zip [Protocol]`" .-> KnockKnockCli.PortArchiver
  KnockKnockCli.UcPurge -. "`Lists repos + referrers; hard-
deletes purged tags [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcPurge -. "`Computes idle window [Protocol]`" .-> KnockKnockCli.PortClock
  KnockKnockCli.UcPurge -. "`Was this digest seen
in prod? [Protocol]`" .-> KnockKnockCli.PortUsageOracle
  KnockKnockCli.UcAudit -. "`Configures TLS/CA + login
per registry [Python]`" .-> KnockKnockCli.UcRegistrySession
  KnockKnockCli.UcAudit -. "`Classifies each image [Python]`" .-> KnockKnockCli.DomCoverage
  KnockKnockCli.UcAudit -. "`Catalog-walks + reads
annotations [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcAudit -. "`Verifies an admission
in place [Protocol]`" .-> KnockKnockCli.PortAttestor
  KnockKnockCli.UcAttach -. "`Configures TLS/CA + login
per registry (host-match or
--registry override) [Python]`" .-> KnockKnockCli.UcRegistrySession
  KnockKnockCli.UcAttach -. "`Detects format, parses &
summarizes the report [Python]`" .-> KnockKnockCli.DomScan
  KnockKnockCli.UcAttach -. "`Resolves the subject digest +
puts the scan referrer [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcAttach -. "`Reads now() [Protocol]`" .-> KnockKnockCli.PortClock
  KnockKnockCli.UcScanWorker -. "`Runs the scan-and-attach
pipeline per reservation [Python]`" .-> KnockKnockCli.UcAttach
  KnockKnockCli.UcGc -. "`Configures TLS/CA + login
per registry [Python]`" .-> KnockKnockCli.UcRegistrySession
  KnockKnockCli.UcGc -. "`Lists repos + scan
referrers; deletes
superseded ones [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcVerify -. "`Configures TLS/CA + login
per registry [Python]`" .-> KnockKnockCli.UcRegistrySession
  KnockKnockCli.UcVerify -. "`Evaluates stamp / sbom / verdict
/ exception outcomes [Python]`" .-> KnockKnockCli.DomVerify
  KnockKnockCli.UcVerify -. "`Reads annotations + lists
SBOM referrers [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcVerify -. "`Reads now() for
freshness [Protocol]`" .-> KnockKnockCli.PortClock
  KnockKnockCli.UcVerify -. "`verify-attestation: returns the
verified VSA and exception
predicates [Protocol]`" .-> KnockKnockCli.PortAttestor
  KnockKnockCli.UcScanWorker -. "`Pure scan decision logic [Python]`" .-> KnockKnockCli.DomScanQueue
  KnockKnockCli.UcScanWorker -. "`Claims and ACKs/NACKs
reservations [Protocol]`" .-> KnockKnockCli.PortQueue
  KnockKnockCli.UcRegistrySession -. "`Calls configure_registry
+ login [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcAdmit -. "`Configures TLS/CA + login
per registry [Python]`" .-> KnockKnockCli.UcRegistrySession
  KnockKnockCli.UcSignVerdicts -. "`Configures TLS/CA + login
per registry [Python]`" .-> KnockKnockCli.UcRegistrySession
  KnockKnockCli.UcPublisher -. "`Writes the tag, last [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcPublisher -. "`Signs the report, the
verdict and the image, or
the exception [Protocol]`" .-> KnockKnockCli.PortAttestor
  KnockKnockCli.UcAdmit -. "`Hands over the judged
image [Python]`" .-> KnockKnockCli.UcPublisher
  KnockKnockCli.UcAdmit -. "`Reads the stamp of
the image [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcAdmit -. "`Reads the admission signature,
lineage and verdicts [Protocol]`" .-> KnockKnockCli.PortAttestor
  KnockKnockCli.UcSignVerdicts -. "`Checks that the digest
is still there [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.UcSignVerdicts -. "`Dates the signature [Protocol]`" .-> KnockKnockCli.PortClock
  KnockKnockCli.UcSignVerdicts -. "`Reads the admission
signature, lineage and
verdicts, signs the report and
the new verdict [Protocol]`" .-> KnockKnockCli.PortAttestor
  KnockKnockCli.AdRegctl -. "`Implements [Protocol]`" .-> KnockKnockCli.PortRegistry
  KnockKnockCli.AdBuildkit -. "`Implements [Protocol]`" .-> KnockKnockCli.PortBuilder
  KnockKnockCli.AdReporter -. "`Implements [Protocol]`" .-> KnockKnockCli.PortReporter
  KnockKnockCli.AdTracer -. "`Implements [Protocol]`" .-> KnockKnockCli.PortTracer
  KnockKnockCli.AdClock -. "`Implements [Protocol]`" .-> KnockKnockCli.PortClock
  KnockKnockCli.AdUsageOracle -. "`Implements [Protocol]`" .-> KnockKnockCli.PortUsageOracle
  KnockKnockCli.AdCosign -. "`Implements [Protocol]`" .-> KnockKnockCli.PortAttestor
  KnockKnockCli.AdSyft -. "`Implements [Protocol]`" .-> KnockKnockCli.PortSbomGenerator
  KnockKnockCli.AdRedisStreams -. "`Implements [Protocol]`" .-> KnockKnockCli.PortQueue
  KnockKnockCli.AdGit -. "`Implements [Protocol]`" .-> KnockKnockCli.PortSource
  KnockKnockCli.AdArchiver -. "`Implements [Protocol]`" .-> KnockKnockCli.PortArchiver
  KnockKnockCli.AdRegctl -. "`Lists tags, inspects digests,
copies images [regctl]`" .-> SourceRegistries
  KnockKnockCli.AdRegctl -. "`Reads mirror state;
copies, stamps, retags,
deletes [regctl (dist-spec)]`" .-> DestRegistries
  KnockKnockCli.AdBuildkit -. "`Submits the hardening
rebuild (internal CA trust,
package mirror) [buildctl]`" .-> Buildkit
  KnockKnockCli.AdTracer -. "`Sends spans [OTLP over HTTP]`" .-> OtelCollector
  KnockKnockCli.AdUsageOracle -. "`Queries prod usage
(KNOCK_USAGE_ORACLE_CMD)
[subprocess (stdin/stdout JSON)]`" .-> UsageOracle
  KnockKnockCli.AdCosign -. "`Signs attestations (DSSE) [cosign]`" .-> SigningService
  KnockKnockCli.AdCosign -. "`Records the signature
(optional) [cosign / rekor]`" .-> TransparencyLog
  KnockKnockCli.AdSyft -. "`Scans the placed
image by digest [syft]`" .-> DestRegistries
  KnockKnockCli.AdRedisStreams -. "`XADD / XAUTOCLAIM / XACK /
XTRIM via RESP3 [redis-py 8]`" .-> RedisBroker
  KnockKnockCli.AdGit -. "`ls-remote to resolve the ref;
depth-1 fetch of the tree [git]`" .-> SourceRepositories
  ProductTeam -. "`Pulls the hardened
images [docker pull (OCI)]`" .-> DestRegistries
  classDef slate fill:#64748b,stroke:#475569,color:#f8fafc
  class PlatformEng,ProductTeam slate
  classDef gray fill:#737373,stroke:#525252,color:#fafafa
  class UpstreamScanner,SourceRegistries,Buildkit,UsageOracle,SigningService,DestRegistries,RedisBroker,SourceRepositories gray
  classDef muted fill:#64748b,stroke:#475569,color:#f8fafc
  class KnockKnockCli.CliMain,KnockKnockCli.UcReconcileRegistry,KnockKnockCli.UcReconcileGit,KnockKnockCli.CliReconcile,KnockKnockCli.CliPurge,KnockKnockCli.CliAudit,KnockKnockCli.CliAttach,KnockKnockCli.CliGc,KnockKnockCli.CliVerify,KnockKnockCli.CliAdmit,KnockKnockCli.CliSignVerdicts,KnockKnockCli.CliScan,KnockKnockCli.UcIntake,KnockKnockCli.CliRender,KnockKnockCli.UcLoader,KnockKnockCli.UcReconcile,KnockKnockCli.UcPurge,KnockKnockCli.UcAudit,KnockKnockCli.UcGc,KnockKnockCli.UcVerify,KnockKnockCli.UcAdmit,KnockKnockCli.UcSignVerdicts,KnockKnockCli.CliDi,KnockKnockCli.UcScanWorker,KnockKnockCli.UcPolicyPlanner,KnockKnockCli.UcReport,KnockKnockCli.UcPublisher,KnockKnockCli.Config,KnockKnockCli.UcAttach,KnockKnockCli.UcRegistrySession muted
  classDef green fill:#428a4f,stroke:#2d5d39,color:#f8fafc
  class KnockKnockCli.DomTransform,KnockKnockCli.DomAttestation,KnockKnockCli.DomSbom,KnockKnockCli.DomStamp,KnockKnockCli.DomPackaging,KnockKnockCli.DomSchema,KnockKnockCli.DomPlanning,KnockKnockCli.DomCoverage,KnockKnockCli.DomVerify,KnockKnockCli.DomScanQueue,OtelCollector,TransparencyLog,KnockKnockCli.DomScan green
  classDef amber fill:#A35829,stroke:#7E451D,color:#FFE0C2
  class KnockKnockCli.AdRegctl,KnockKnockCli.AdBuildkit,KnockKnockCli.AdReporter,KnockKnockCli.AdTracer,KnockKnockCli.AdClock,KnockKnockCli.AdUsageOracle,KnockKnockCli.AdCosign,KnockKnockCli.AdSyft,KnockKnockCli.AdRedisStreams,KnockKnockCli.AdGit,KnockKnockCli.AdArchiver amber
  classDef indigo fill:#6366f1,stroke:#4f46e5,color:#eef2ff
  class KnockKnockCli.PortBuilder,KnockKnockCli.PortReporter,KnockKnockCli.PortTracer,KnockKnockCli.PortUsageOracle,KnockKnockCli.PortAttestor,KnockKnockCli.PortSbomGenerator,KnockKnockCli.PortQueue,KnockKnockCli.PortSource,KnockKnockCli.PortArchiver,KnockKnockCli.PortClock,KnockKnockCli.PortRegistry indigo
  linkStyle 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71,72,73,74,75,76,77,78,79,80,81,82,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119,120,121,122,123,124,125,126,127,128,129,130,131,132,133 stroke:#8D8D8D,stroke-dasharray:8 4
```
<!-- /likec4:component -->
