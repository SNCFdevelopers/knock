# Admit an image where it is

An image was built in-house, or is already in your registry, and your cluster only runs admitted
images. `knock admit` admits it on its own digest. It copies, tags and stamps nothing.

Keep [a policy](../reference/glossary.md#mirrorpolicy) for an image that comes from outside: the copy
keeps it available, and brings hardening, the stamp and the SBOM.

## 1. Declare the repositories

List where images may be admitted this way. Each value is a host, a namespace or a repository:

```bash
export KNOCK_ADMIT_IN_PLACE='["registry.example.com/apps"]'
```

The list is empty by default, and `knock admit` then refuses every image. Keep it in a reviewed file,
next to the admission key, and leave out the repositories that your policies fill.

## 2. Judge the digest

Analyze the image by digest with regis, with a playbook that marks the tiers that accept an image
(`accepts: true`). The report must conclude `accepted` on this digest.

## 3. Admit it

Use the admission key, the one of `reconcile` and `promote`:

```bash
export KNOCK_ATTEST_SIGNER=key
export KNOCK_ATTEST_KEY_REF=/keys/admission.key
export KNOCK_ATTEST_BUILDER_ID=https://knock.example.com

knock admit registry.example.com/apps/web@sha256:… --report report.json
# admitted  registry.example.com/apps/web@sha256:…
```

If other keys sign re-judgments, name them in
[`KNOCK_ATTEST_VERDICT_SIGNERS`](verify-gate.md#trust-the-key-that-signs-re-judgments). Otherwise
knock does not see that one of them withdrew the admission.

| Exit code | Meaning |
|---|---|
| 0 | `admitted`, or `unchanged`: already admitted on this same report |
| 1 | refused, and nothing was signed. The message says why: the report, a stamp without a signed lineage, or an earlier admission on another report |
| 2 | the registry or cosign failed: run the command again |
| 3 | the repository is not declared, the image is not named by digest, or the configuration is wrong |

## 4. Check it

```bash
knock verify registry.example.com/apps/web@sha256:…
```

`verify` and the [Kyverno example](../reference/examples/admission.md) need no change.
[`knock audit --in-place`](audit-coverage.md#images-admitted-in-place) lists the image as `IN-PLACE`.

## Judge it again

An image is admitted once. For a new report, or a changed playbook, use
[`knock sign-verdicts`](sign-a-rejudgment.md): it confirms the admission or withdraws it.
