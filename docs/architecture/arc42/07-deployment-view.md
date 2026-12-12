# Deployment View

One deployment per worked example, plus the public showcase. The demo is the blueprint: the first two share one kustomize base.

## Greenfield — full GitOps platform (Reference B, advanced)

The single reference, which on kind is the demo (`mise run demo`) and adopts unchanged to a real cluster: an Argo App-of-Apps brings up ESO + OpenBao (wave 0) then knock + `buildkitd` (wave 1), reconciles the reference policy (busybox copy + debian rebuild) git-sync'd from the policy repo, pushes to a throwaway Zot (registry + built-in UI) applied out-of-band, and uploads each rebuilt image's SBOM to an off-the-shelf Dependency-Track — the worked-example currency consumer (ADR 0035). KEDA + Prometheus autoscaling is an optional add-on (`components/keda-buildkitd`), deliberately off this path.

<!-- likec4:deployReference -->
```mermaid
---
title: "Greenfield — full GitOps platform (Reference B, advanced)"
---
graph TB
  subgraph RefEnvKubernetesCluster["`Kubernetes cluster (Kubernetes)`"]
    subgraph RefEnvKubernetesCluster.NamespaceArgocd["`namespace: argocd (Namespace)`"]
      RefEnvKubernetesCluster.NamespaceArgocd.RfRoot@{ shape: rectangle, label: "Application: knock-root (ArgoCD)" }
      RefEnvKubernetesCluster.NamespaceArgocd.RfArgo@{ shape: rectangle, label: "ArgoCD" }
    end
    subgraph RefEnvKubernetesCluster.NamespaceKnock["`namespace: knock (Namespace)`"]
      subgraph RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile["`CronJob: knock-reconcile (Kubernetes CronJob)`"]
        RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile.RfGit@{ shape: rectangle, label: "git-sync sidecar (git-sync)" }
        RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile.RfKnock@{ shape: rectangle, label: "knock CLI" }
      end
      RefEnvKubernetesCluster.NamespaceKnock.RfBlast@{ shape: rectangle, label: "Job: blast-radius (regctl)" }
      RefEnvKubernetesCluster.NamespaceKnock.RfPublishSbom@{ shape: rectangle, label: "Job: knock-publish-sbom (Kubernetes Job)" }
      RefEnvKubernetesCluster.NamespaceKnock.RfGc@{ shape: rectangle, label: "CronJob: knock-gc (Kubernetes CronJob)" }
      RefEnvKubernetesCluster.NamespaceKnock.RfScanAttach@{ shape: rectangle, label: "Job: knock-scan-attach (Kubernetes Job)" }
      subgraph RefEnvKubernetesCluster.NamespaceKnock.RfMarkedWorkloads["`marked workloads (team-a/b/c) (Kubernetes Deployment)`"]
        RefEnvKubernetesCluster.NamespaceKnock.RfMarkedWorkloads.RfPausePods@{ shape: rectangle, label: "pause pods (Kubernetes Pod)" }
      end
      RefEnvKubernetesCluster.NamespaceKnock.RfDt@{ shape: rectangle, label: "Deployment: dependency-track (own app) (Kubernetes Deployment)" }
      subgraph RefEnvKubernetesCluster.NamespaceKnock.DeploymentBuildkitdOwnApp["`Deployment: buildkitd (own app) (Kubernetes Deployment)`"]
        RefEnvKubernetesCluster.NamespaceKnock.DeploymentBuildkitdOwnApp.RfBuild@{ shape: rectangle, label: "BuildKit" }
      end
      RefEnvKubernetesCluster.NamespaceKnock.RfEsObj@{ shape: rectangle, label: "ExternalSecret + ClusterSecretStore (ExternalSecret)" }
    end
    subgraph RefEnvKubernetesCluster.NamespaceRegistry["`namespace: registry (Namespace)`"]
      RefEnvKubernetesCluster.NamespaceRegistry.RfDest@{ shape: rectangle, label: "Destination Registries" }
    end
    subgraph RefEnvKubernetesCluster.NamespaceExternalSecrets["`namespace: external-secrets (Namespace)`"]
      RefEnvKubernetesCluster.NamespaceExternalSecrets.RfEso@{ shape: rectangle, label: "External Secrets Operator (ESO)" }
    end
    subgraph RefEnvKubernetesCluster.NamespaceOpenbao["`namespace: openbao (Namespace)`"]
      RefEnvKubernetesCluster.NamespaceOpenbao.RfBao@{ shape: rectangle, label: "OpenBao (OpenBao)" }
    end
  end
  subgraph RefEnvGitHost["`Git host (Git server)`"]
    RefEnvGitHost.RfRepo@{ shape: rectangle, label: "Manifests repo (git / GitOps)" }
    RefEnvGitHost.RfPolicyRepo@{ shape: rectangle, label: "Policy repo (org) (git / GitOps)" }
  end
  subgraph RefEnvInternetOrgNetwork["`Internet / org network (Network)`"]
    RefEnvInternetOrgNetwork.RfSrc@{ shape: rectangle, label: "Source Registries" }
  end
  RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile.RfKnock -. "`[...]`" .-> RefEnvKubernetesCluster.NamespaceKnock.DeploymentBuildkitdOwnApp.RfBuild
  RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile.RfKnock -. "`Reads the registry
roster [env (secretRef)]`" .-> RefEnvKubernetesCluster.NamespaceKnock.RfEsObj
  RefEnvKubernetesCluster.NamespaceKnock.RfBlast -. "`Lists pods, joins digest -> cluster
(kube API) [kubectl / kube API]`" .-> RefEnvKubernetesCluster.NamespaceKnock.RfMarkedWorkloads.RfPausePods
  RefEnvKubernetesCluster.NamespaceKnock.RfPublishSbom -. "`Uploads the SBOM
[Dependency-Track API]`" .-> RefEnvKubernetesCluster.NamespaceKnock.RfDt
  RefEnvKubernetesCluster.NamespaceArgocd.RfRoot -. "`Syncs the knock install [ArgoCD]`" .-> RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile.RfKnock
  RefEnvKubernetesCluster.NamespaceArgocd.RfRoot -. "`Syncs the buildkitd app [ArgoCD]`" .-> RefEnvKubernetesCluster.NamespaceKnock.DeploymentBuildkitdOwnApp.RfBuild
  RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile.RfKnock -. "`[...]`" .-> RefEnvKubernetesCluster.NamespaceRegistry.RfDest
  RefEnvKubernetesCluster.NamespaceKnock.RfEsObj -. "`Requests the roster Secret [ESO]`" .-> RefEnvKubernetesCluster.NamespaceExternalSecrets.RfEso
  RefEnvKubernetesCluster.NamespaceKnock.RfBlast -. "`Reads provenance stamps [regctl]`" .-> RefEnvKubernetesCluster.NamespaceRegistry.RfDest
  RefEnvKubernetesCluster.NamespaceKnock.RfGc -. "`Collects superseded
scan referrers [regctl]`" .-> RefEnvKubernetesCluster.NamespaceRegistry.RfDest
  RefEnvKubernetesCluster.NamespaceKnock.RfPublishSbom -. "`Fetches the CycloneDX
SBOM referrer [regctl]`" .-> RefEnvKubernetesCluster.NamespaceRegistry.RfDest
  RefEnvKubernetesCluster.NamespaceKnock.RfScanAttach -. "`Fetches the SBOM referrer;
attaches grype’s SARIF [regctl]`" .-> RefEnvKubernetesCluster.NamespaceRegistry.RfDest
  RefEnvKubernetesCluster.NamespaceExternalSecrets.RfEso -. "`Reads knock/registries [vault API]`" .-> RefEnvKubernetesCluster.NamespaceOpenbao.RfBao
  RefEnvKubernetesCluster.NamespaceArgocd.RfArgo -. "`Pulls manifests (App-of-Apps) [git]`" .-> RefEnvGitHost.RfRepo
  RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile.RfGit -. "`Pulls policies [git]`" .-> RefEnvGitHost.RfPolicyRepo
  RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile.RfKnock -. "`[...]`" .-> RefEnvInternetOrgNetwork.RfSrc
  classDef gray fill:#737373,stroke:#525252,color:#fafafa
  class RefEnvKubernetesCluster.NamespaceArgocd.RfRoot,RefEnvKubernetesCluster.NamespaceArgocd.RfArgo,RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile.RfGit,RefEnvKubernetesCluster.NamespaceKnock.RfBlast,RefEnvKubernetesCluster.NamespaceKnock.RfPublishSbom,RefEnvKubernetesCluster.NamespaceKnock.RfGc,RefEnvKubernetesCluster.NamespaceKnock.RfScanAttach,RefEnvKubernetesCluster.NamespaceKnock.RfDt,RefEnvKubernetesCluster.NamespaceKnock.RfEsObj,RefEnvGitHost.RfRepo,RefEnvGitHost.RfPolicyRepo,RefEnvKubernetesCluster.NamespaceKnock.RfMarkedWorkloads.RfPausePods,RefEnvKubernetesCluster.NamespaceKnock.DeploymentBuildkitdOwnApp.RfBuild,RefEnvInternetOrgNetwork.RfSrc,RefEnvKubernetesCluster.NamespaceRegistry.RfDest,RefEnvKubernetesCluster.NamespaceExternalSecrets.RfEso,RefEnvKubernetesCluster.NamespaceOpenbao.RfBao gray
  classDef blue fill:#3b82f6,stroke:#2563eb,color:#eff6ff
  class RefEnvKubernetesCluster.NamespaceKnock.CronjobKnockReconcile.RfKnock blue
  linkStyle 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 stroke:#8D8D8D,stroke-dasharray:8 4
```
<!-- /likec4:deployReference -->

## Brownfield — drop-in to existing intake

The escape hatch (`mise run local`, `kubectl apply -k overlays/local`): `buildkitd` + a throwaway Zot (registry + built-in UI), a plain-secret roster, no operators, and the same Dependency-Track glue for the SBOM publish loop (ADR 0035). Reconciles the same reference policy and renders local, uncommitted manifests.

<!-- likec4:deployLocal -->
```mermaid
---
title: "mise run local)"
---
graph TB
  subgraph LocalEnvOperatorHost["`Operator host (macOS / Linux)`"]
    subgraph LocalEnvOperatorHost.KindCluster["`kind cluster (kind)`"]
      subgraph LocalEnvOperatorHost.KindCluster.NamespaceKnock["`namespace: knock (Namespace)`"]
        subgraph LocalEnvOperatorHost.KindCluster.NamespaceKnock.CronjobKnockReconcile["`CronJob: knock-reconcile (Kubernetes CronJob)`"]
          LocalEnvOperatorHost.KindCluster.NamespaceKnock.CronjobKnockReconcile.LoKnock@{ shape: rectangle, label: "knock CLI" }
          LocalEnvOperatorHost.KindCluster.NamespaceKnock.CronjobKnockReconcile.LoGit@{ shape: rectangle, label: "git-sync sidecar (git-sync)" }
        end
        subgraph LocalEnvOperatorHost.KindCluster.NamespaceKnock.DeploymentBuildkitd["`Deployment: buildkitd (Kubernetes Deployment)`"]
          LocalEnvOperatorHost.KindCluster.NamespaceKnock.DeploymentBuildkitd.LoBuild@{ shape: rectangle, label: "BuildKit" }
        end
        LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoSecret@{ shape: rectangle, label: "Secret: knock-registries (Secret)" }
        LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoBlast@{ shape: rectangle, label: "Job: blast-radius (regctl)" }
        LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoPublishSbom@{ shape: rectangle, label: "Job: knock-publish-sbom (Kubernetes Job)" }
        LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoGc@{ shape: rectangle, label: "CronJob: knock-gc (Kubernetes CronJob)" }
        LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoScanAttach@{ shape: rectangle, label: "Job: knock-scan-attach (Kubernetes Job)" }
        subgraph LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoMarkedWorkloads["`marked workloads (team-a/b/c) (Kubernetes Deployment)`"]
          LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoMarkedWorkloads.LoPausePods@{ shape: rectangle, label: "pause pods (Kubernetes Pod)" }
        end
        LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoDt@{ shape: rectangle, label: "Deployment: dependency-track (own app) (Kubernetes Deployment)" }
      end
      subgraph LocalEnvOperatorHost.KindCluster.NamespaceRegistry["`namespace: registry (Namespace)`"]
        LocalEnvOperatorHost.KindCluster.NamespaceRegistry.LoDest@{ shape: rectangle, label: "Destination Registries" }
      end
    end
    LocalEnvOperatorHost.LoRepo@{ shape: rectangle, label: "Policy repo (git / GitOps)" }
  end
  subgraph LocalEnvInternet["`Internet (Network)`"]
    LocalEnvInternet.LoSrc@{ shape: rectangle, label: "Source Registries" }
  end
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.CronjobKnockReconcile.LoKnock -. "`[...]`" .-> LocalEnvOperatorHost.KindCluster.NamespaceKnock.DeploymentBuildkitd.LoBuild
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.CronjobKnockReconcile.LoKnock -. "`Reads the registry
roster [env (secretRef)]`" .-> LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoSecret
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoBlast -. "`Lists pods, joins digest -> cluster
(kube API) [kubectl / kube API]`" .-> LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoMarkedWorkloads.LoPausePods
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoPublishSbom -. "`Uploads the SBOM
[Dependency-Track API]`" .-> LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoDt
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.CronjobKnockReconcile.LoKnock -. "`[...]`" .-> LocalEnvOperatorHost.KindCluster.NamespaceRegistry.LoDest
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoBlast -. "`Reads provenance stamps [regctl]`" .-> LocalEnvOperatorHost.KindCluster.NamespaceRegistry.LoDest
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoGc -. "`Collects superseded
scan referrers [regctl]`" .-> LocalEnvOperatorHost.KindCluster.NamespaceRegistry.LoDest
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoPublishSbom -. "`Fetches the CycloneDX
SBOM referrer [regctl]`" .-> LocalEnvOperatorHost.KindCluster.NamespaceRegistry.LoDest
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoScanAttach -. "`Fetches the SBOM referrer;
attaches grype’s SARIF [regctl]`" .-> LocalEnvOperatorHost.KindCluster.NamespaceRegistry.LoDest
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.CronjobKnockReconcile.LoGit -. "`Pulls policies [git]`" .-> LocalEnvOperatorHost.LoRepo
  LocalEnvOperatorHost.KindCluster.NamespaceKnock.CronjobKnockReconcile.LoKnock -. "`[...]`" .-> LocalEnvInternet.LoSrc
  classDef blue fill:#3b82f6,stroke:#2563eb,color:#eff6ff
  class LocalEnvOperatorHost.KindCluster.NamespaceKnock.CronjobKnockReconcile.LoKnock blue
  classDef gray fill:#737373,stroke:#525252,color:#fafafa
  class LocalEnvOperatorHost.KindCluster.NamespaceKnock.CronjobKnockReconcile.LoGit,LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoSecret,LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoBlast,LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoPublishSbom,LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoGc,LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoScanAttach,LocalEnvOperatorHost.LoRepo,LocalEnvOperatorHost.KindCluster.NamespaceKnock.DeploymentBuildkitd.LoBuild,LocalEnvInternet.LoSrc,LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoDt,LocalEnvOperatorHost.KindCluster.NamespaceKnock.LoMarkedWorkloads.LoPausePods,LocalEnvOperatorHost.KindCluster.NamespaceRegistry.LoDest gray
  linkStyle 0,1,2,3,4,5,6,7,8,9,10 stroke:#8D8D8D,stroke-dasharray:8 4
```
<!-- /likec4:deployLocal -->

## Showcase — public proof (GitHub Actions to GHCR)

The public proof (ADR 0046), and the one deployment sharing neither the cluster nor the kustomize base: knock on a CI runner. A scheduled workflow in a separate thin repo checks the *same* reference policies out of this one at a pinned ref — never copied, so they cannot drift — and publishes stamped, SBOM-carrying, keyless-signed images to GHCR, where the signing identity is the workflow URL itself. `verify.sh` replays the README's own commands against the result, so a half-stamped publish never goes public. No coverage walk: GHCR serves no OCI catalog.

<!-- likec4:deployShowcase -->
```mermaid
---
title: "Showcase — public proof (GitHub Actions -> GHCR)"
---
graph TB
  subgraph ShowcaseEnvGithubActionsRunner["`GitHub Actions runner (GitHub Actions)`"]
    subgraph ShowcaseEnvGithubActionsRunner.ContainerKnock["`container: knock (Docker)`"]
      ShowcaseEnvGithubActionsRunner.ContainerKnock.ShKnock@{ shape: rectangle, label: "knock CLI" }
    end
    ShowcaseEnvGithubActionsRunner.ShPolicies@{ shape: rectangle, label: "Pinned policy checkout (git)" }
    subgraph ShowcaseEnvGithubActionsRunner.ContainerBuildkitd["`container: buildkitd (Docker)`"]
      ShowcaseEnvGithubActionsRunner.ContainerBuildkitd.ShBuild@{ shape: rectangle, label: "BuildKit" }
    end
    ShowcaseEnvGithubActionsRunner.ShBypass@{ shape: rectangle, label: "Bypass push (regctl)" }
    ShowcaseEnvGithubActionsRunner.ShVerify@{ shape: rectangle, label: "verify.sh (regctl / cosign)" }
  end
  subgraph ShowcaseEnvInternet["`Internet (Network)`"]
    ShowcaseEnvInternet.ShSrc@{ shape: rectangle, label: "Source Registries" }
  end
  subgraph ShowcaseEnvGithubSigstore["`GitHub / Sigstore (Internet)`"]
    ShowcaseEnvGithubSigstore.ShGhcr@{ shape: rectangle, label: "Destination Registries" }
    ShowcaseEnvGithubSigstore.ShSigning@{ shape: rectangle, label: "Signing / Key service" }
    ShowcaseEnvGithubSigstore.ShRekor@{ shape: rectangle, label: "Transparency log (Rekor)" }
  end
  ShowcaseEnvGithubActionsRunner.ContainerKnock.ShKnock -. "`Reads the pinned
policies [filesystem]`" .-> ShowcaseEnvGithubActionsRunner.ShPolicies
  ShowcaseEnvGithubActionsRunner.ContainerKnock.ShKnock -. "`[...]`" .-> ShowcaseEnvGithubActionsRunner.ContainerBuildkitd.ShBuild
  ShowcaseEnvGithubActionsRunner.ContainerKnock.ShKnock -. "`[...]`" .-> ShowcaseEnvGithubSigstore.ShGhcr
  ShowcaseEnvGithubActionsRunner.ContainerKnock.ShKnock -. "`[...]`" .-> ShowcaseEnvGithubSigstore.ShSigning
  ShowcaseEnvGithubActionsRunner.ContainerKnock.ShKnock -. "`[...]`" .-> ShowcaseEnvGithubSigstore.ShRekor
  ShowcaseEnvGithubActionsRunner.ContainerKnock.ShKnock -. "`[...]`" .-> ShowcaseEnvInternet.ShSrc
  ShowcaseEnvGithubActionsRunner.ShBypass -. "`Pushes an unstamped,
unsigned image [regctl]`" .-> ShowcaseEnvGithubSigstore.ShGhcr
  ShowcaseEnvGithubActionsRunner.ShVerify -. "`Re-reads the stamp and
the SBOM referrer [regctl]`" .-> ShowcaseEnvGithubSigstore.ShGhcr
  ShowcaseEnvGithubActionsRunner.ShVerify -. "`Verifies the attestation
identity [cosign]`" .-> ShowcaseEnvGithubSigstore.ShRekor
  classDef blue fill:#3b82f6,stroke:#2563eb,color:#eff6ff
  class ShowcaseEnvGithubActionsRunner.ContainerKnock.ShKnock blue
  classDef gray fill:#737373,stroke:#525252,color:#fafafa
  class ShowcaseEnvGithubActionsRunner.ShPolicies,ShowcaseEnvGithubActionsRunner.ShBypass,ShowcaseEnvGithubActionsRunner.ShVerify,ShowcaseEnvGithubActionsRunner.ContainerBuildkitd.ShBuild,ShowcaseEnvInternet.ShSrc,ShowcaseEnvGithubSigstore.ShGhcr,ShowcaseEnvGithubSigstore.ShSigning gray
  classDef green fill:#428a4f,stroke:#2d5d39,color:#f8fafc
  class ShowcaseEnvGithubSigstore.ShRekor green
  linkStyle 0,1,2,3,4,5,6,7,8 stroke:#8D8D8D,stroke-dasharray:8 4
```
<!-- /likec4:deployShowcase -->

These views track the [`deploy/`](../../../deploy) manifests and the [`docs/examples/reference/`](../../examples/reference) policy: keep them in step when a manifest or the reference policy changes. Optionally, a sharded Indexed Job replaces the CronJob for horizontal scale-out.
