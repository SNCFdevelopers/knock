# Admission gate (Kyverno)

The consumer side of the [admission verdict](../../explanation/attestations.md#the-admission-verdict): a Kyverno `ClusterPolicy` that admits a Pod only if every image carries a verdict signed by knock's admission key. The verdict is a SLSA Verification Summary Attestation (`https://slsa.dev/verification_summary/v1`). The policy requires `verificationResult: PASSED` and a `timeVerified` within a configured max-age. A verdict carries no expiry field: the reader sets the age it tolerates, and a re-judgment writes a newer verdict.

Adapt three things to your environment: `imageReferences` (your front-door registry glob), `publicKeys` (the admission signer's public key), and the `-720h` window (your max-age). Also validate the Kyverno time expression against your Kyverno version.

[`docs/examples/admission/require-fresh-knock-verdict.yaml`](../../examples/admission/require-fresh-knock-verdict.yaml)

Apply it: `kubectl apply -f docs/examples/admission/require-fresh-knock-verdict.yaml`. It requires Kyverno in the cluster, and verdicts signed by knock at admission (`admit: true` with `evidence.report` in the plan). The result of `knock attach --fail-on` is not a verdict, and this policy refuses it.
