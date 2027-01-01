# Admission gate (Kyverno)

The consumer side of the [verdict](../../explanation/attestations.md#the-admission-verdict): a Kyverno `ImageValidatingPolicy` that admits a Pod only if the last verdict signed on every image says `PASSED`, on recent findings. The verdict is a SLSA Verification Summary Attestation (`https://slsa.dev/verification_summary/v1`).

> [!IMPORTANT]
> It needs Kyverno 1.20 or later. Earlier versions do not order the attestations of an image: the `PASSED` of the admission could hide the `FAILED` of a re-judgment.

[`docs/examples/admission/require-fresh-knock-verdict.yaml`](../../examples/admission/require-fresh-knock-verdict.yaml)

- **Two signers, one check.** `admission` is the key of `reconcile` and `promote`. `orchestrator` is the key of `sign-verdicts`. Both are named in the same `verifyAttestationSignatures`, and Kyverno keeps the last verdict signed among them all.
- **The order.** With keys and no transparency log, Kyverno reads the `timestamp` knock signs in each verdict. With a log or a timestamp authority, it reads the time of the signature there.
- **The age.** A verdict carries no expiry field: the reader sets the age it tolerates, on `timeVerified`. This is the time of the analysis, so a re-judgment on the same report does not make it fresh.

Adapt four things to your environment: `matchImageReferences` (your front-door registry), the two public keys, and the `720h` window (your max-age). If nobody judges your images again, remove the `orchestrator` attestor from both places.

Apply it: `kubectl apply -f docs/examples/admission/require-fresh-knock-verdict.yaml`. It needs verdicts signed by knock at admission (`admit: true` with `evidence.report` in the plan). The result of `knock attach --fail-on` is not a verdict: when it is the last one signed on an image, this policy refuses the image. It also refuses an image [placed by exception](../../explanation/attestations.md#an-image-placed-by-exception), which carries no verdict. To let such an image run, add an exception on the cluster side, with a Kyverno `PolicyException`.

[`docs/examples/admission/rejudgments.json`](../../examples/admission/rejudgments.json) is what an orchestrator hands [`knock sign-verdicts`](../../how-to/sign-a-rejudgment.md) to sign a re-judgment.
