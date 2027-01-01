# Sign the verdict of a re-judgment

A playbook changed, and images already placed were judged again. `knock sign-verdicts` records the
new verdicts on them, `PASSED` or `FAILED`. It copies, tags and stamps nothing, and does not sign the
images. knock judges nothing either: you bring the report and the result.

## 1. Judge again

Replay the playbook on the report you kept, without a new scan (`regis evaluate`), or analyze the
image anew. Decide `PASSED` or `FAILED`.

## 2. Write the document

One entry per image, with the placed digest and the path of the report, relative to the document
([schema](../reference/schemas/rejudgments.md)):

```json
{
  "apiVersion": "knock.io/v1alpha1",
  "kind": "Rejudgments",
  "entries": [
    {
      "destination": "registry.example.com/hub/redis",
      "digest": "sha256:…",
      "result": "FAILED",
      "evidence": { "report": "reports/redis.json" }
    }
  ]
}
```

The report may be about the source of the image, when the image inherits its verdict: a copy, or a
rebuild that only adds to its source.

## 3. Sign

Sign with the key of whoever judged, not with the admission key, and trust the admission key: knock
reads the link between an image and its source in the lineage that key signed.

```bash
export KNOCK_ATTEST_SIGNER=key
export KNOCK_ATTEST_KEY_REF=/keys/orchestrator.key
export KNOCK_ATTEST_BUILDER_ID=https://orchestrator.example.com
export KNOCK_ATTEST_VERDICT_SIGNERS='[{"key": "/keys/admission.pub"}]'

knock sign-verdicts --rejudgments rejudgments.json --out signed.json
```

`--out` says what happened to each entry ([schema](../reference/schemas/signed-verdicts.md)):

| `status` | Meaning | Exit code |
|---|---|---|
| `signed` | the new verdict is on the image | 0 |
| `unchanged` | the last verdict already says this on this report: nothing was signed | 0 |
| `absent` | the registry no longer holds the digest | 0 |
| `refused` | the report is not about this image, or names no single playbook | 1 |
| `failed` | the registry or cosign failed: send the entry again | 2 |

One entry never stops the others, and the command exits with the worst code. Sending the same
document again is safe. A document or a report that cannot be read exits 3, before anything is signed.

## 4. Make the readers trust the key

A reader that does not know the orchestrator's key still sees the verdict of the admission. Before
the first re-judgment, add the key to:

- `knock verify`, with [`KNOCK_ATTEST_VERDICT_SIGNERS`](verify-gate.md#trust-the-key-that-signs-re-judgments);
- Kyverno, as in [the admission gate example](../reference/examples/admission.md).

The last verdict signed then wins, by the time knock writes in it. Keep the clocks of the signing
machines in step.
