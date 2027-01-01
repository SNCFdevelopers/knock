# Admission gate (Kyverno)

The consumer side of the [verdict](../../explanation/attestations.md#the-admission-verdict): a Kyverno `ImageValidatingPolicy` that admits a Pod only if knock admitted each of its images, and if the last verdict signed on them says `PASSED`, on recent findings.

| Check | What it reads | Key | What it proves |
|---|---|---|---|
| Admission | the image signature, of type `https://sigstore.dev/cosign/sign/v1` | `admission` only | knock admitted this digest on an accepted verdict, placed by knock or [in place](../../how-to/admit-in-place.md). It never expires and is never removed |
| Verdict | the last SLSA Verification Summary Attestation (`https://slsa.dev/verification_summary/v1`) | `admission` or `orchestrator` | the last judgment of this digest, in this repository, still accepts it. It does not say that knock admitted it |

Neither check is enough alone. Without the first, an image that never went through admission gets in with a `PASSED` from the orchestrator. Without the second, an admitted image stays accepted after a `FAILED`.

> [!IMPORTANT]
> It needs Kyverno 1.20 or later. Earlier versions do not order the attestations of an image: the `PASSED` of the admission could hide the `FAILED` of a re-judgment.

[`docs/examples/admission/require-fresh-knock-verdict.yaml`](../../examples/admission/require-fresh-knock-verdict.yaml)

- **The type of the signature.** `verifyImageSignatures` is not enough: it accepts an image that only carries attestations, and the admission key attests every image knock places, admitted or not. The policy asks for the type of the image signature instead.
- **Two signers, one verdict.** `admission` is the key of `reconcile` and `promote`. `orchestrator` is the key of `sign-verdicts`. Both are named in the same `verifyAttestationSignatures`, and Kyverno keeps the last verdict signed among them all.
- **The order.** With keys and no transparency log, Kyverno reads the `timestamp` knock signs in each verdict. With a log or a timestamp authority, it reads the time of the signature there.
- **The age.** A verdict carries no expiry field: the reader sets the age it tolerates, on `timeVerified`. This is the time of the analysis, so a re-judgment on the same report does not make it fresh.
- **No date in the future.** A verdict whose `timestamp` or `timeVerified` is more than 5 minutes ahead of the cluster's clock is refused: it would win over every later verdict, and never get too old. Kyverno also orders by fields knock does not write, such as `metadata.timestamp`, so the policy refuses a verdict that carries any other field.
- **The name.** A signature binds a digest, so an admitted `redis` copied over `nginx` keeps its signatures. The policy compares the repository in the verdict's `resourceUri` with the one the Pod asks for.

If the cluster pulls from a replica, its verdicts name the original registry, and the policy refuses every image. Declare the replica in the `names` variable: the example shows the expression to add.

Adapt four things to your environment: `matchImageReferences` (your front-door registry), the two public keys, and the `720h` window (your max-age). If nobody judges your images again, remove the `orchestrator` attestor from both places. Never add it to the admission check.

Apply it: `kubectl apply -f docs/examples/admission/require-fresh-knock-verdict.yaml`. It needs images admitted by knock (`admit: true` with `evidence.report` in the plan, or [`knock admit`](../../how-to/admit-in-place.md) for an image already in the registry). The result of `knock attach --fail-on` is not a verdict: when it is the last one signed on an image, this policy refuses the image. It also refuses an image [placed by exception](../../explanation/attestations.md#an-image-placed-by-exception), which carries neither an image signature nor a verdict. To let such an image run, add an exception on the cluster side, with a Kyverno `PolicyException` (off by default: `--enablePolicyException`).

## What it checks, and when

- **Every image of the Pod**: `containers`, `initContainers`, and the `ephemeralContainers` that `kubectl debug` adds.
- **When a Pod is created, or when one of its images changes.** Any other update passes, so that a running Pod whose verdict has since failed or aged can still be cleaned up.
- **Deployments, StatefulSets, DaemonSets, ReplicaSets, Jobs and CronJobs too**: Kyverno applies the policy to their Pod template.

## What it does not cover

- **Images from another registry.** An image that `matchImageReferences` does not cover starts without any check, even next to an admitted one. Restrict the registries with another policy.
- **A tag moved inside one repository.** An older admitted image of the same repository passes. Deploy by digest to rule it out.
- **Pods already running.** A `FAILED` stops no Pod: it refuses the next one.
- **The namespaces Kyverno leaves out**: `kube-system` and its own, with the default values of its Helm chart.
- **The `FAILED` of a key it does not name.** With the admission key alone, the policy keeps reading the older `PASSED`, until the age limit.

The kind bench of `uske` [checks these cases in a cluster](https://github.com/SNCFdevelopers/uske/blob/main/docs/how-to/refuse-without-proof.md).

[`docs/examples/admission/rejudgments.json`](../../examples/admission/rejudgments.json) is what an orchestrator hands [`knock sign-verdicts`](../../how-to/sign-a-rejudgment.md) to sign a re-judgment.
