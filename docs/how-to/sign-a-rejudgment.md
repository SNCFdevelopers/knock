# Sign the verdict of a re-judgment

A playbook changed, and images already placed were judged again. `knock sign-verdicts` records the
new verdicts on them, `PASSED` or `FAILED`, with the reports they rest on. It copies, tags and stamps
nothing, and does not sign the images. knock judges nothing either: you bring the report and the
result, and knock refuses a result that the report does not conclude.

## 1. Judge again

Replay the playbook on the report you kept, without a new scan (`regis evaluate`), or analyze the
image anew. The result follows the `conclusion` of the report:

| `playbooks[0].conclusion` | `result` |
|---|---|
| `accepted` | `PASSED` |
| `refused` | `FAILED` |
| `inconclusive`, or absent | none: send no entry, and the last verdict signed stays in force |

regis writes a conclusion when the playbook marks the tiers that accept an image (`accepts: true`).
To withdraw an admission, you need a report that concludes `refused`.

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

`PASSED` is for images knock admitted: a re-judgment can confirm an admission or withdraw it, not
replace it. `FAILED` can be signed on any placed image, including one
[placed by exception](../explanation/attestations.md#an-image-placed-by-exception).

## 3. Sign

Sign with the key of whoever judged, not with the admission key. Name the admission key in
`KNOCK_ATTEST_ADMISSION_SIGNER`: knock checks the image signature against it, and reads the link
between an image and its source in the lineage it signed.

```bash
export KNOCK_ATTEST_SIGNER=key
export KNOCK_ATTEST_KEY_REF=/keys/orchestrator.key
export KNOCK_ATTEST_BUILDER_ID=https://orchestrator.example.com
export KNOCK_ATTEST_ADMISSION_SIGNER='{"key": "/keys/admission.pub"}'

knock sign-verdicts --rejudgments rejudgments.json --out signed.json
```

Without `KNOCK_ATTEST_ADMISSION_SIGNER`, knock looks for an image signature by its own key, and
refuses every `PASSED` when another key admits.

`--out` says what happened to each entry ([schema](../reference/schemas/signed-verdicts.md)):

| `status` | Meaning | Exit code |
|---|---|---|
| `signed` | the new verdict and its report are on the image | 0 |
| `unchanged` | the last verdict already says this on this report: nothing was signed | 0 |
| `absent` | the registry no longer holds the digest | 0 |
| `refused` | see `reason` | 1 |
| `failed` | the registry or cosign failed: send the entry again | 2 |

| `reason` | Meaning |
|---|---|
| `not-admitted` | the entry says `PASSED`, and the image carries no admission signature |
| `conclusion-mismatch` | the report concludes otherwise, or carries no conclusion |
| `report-mismatch` | the report is not about this image, or names no single playbook |
| `report-future-dated` | the report is dated more than 5 minutes ahead of knock's clock |
| `report-missing` | no report was handed |

One entry never stops the others, and the command exits with the worst code. Sending the same
document again is safe, even after an interruption: neither a report nor a verdict is signed twice. A document or a report that cannot be read exits 3, before anything is signed.

## 4. Make the readers trust the key

A reader that does not know the orchestrator's key still sees the verdict of the admission, and
[only the age limit bounds the delay](../explanation/threat-model.md#a-reader-that-does-not-trust-the-re-judgment-key). Before
the first re-judgment, add the key to:

- `knock verify`, with [`KNOCK_ATTEST_VERDICT_SIGNERS`](verify-gate.md#trust-the-key-that-signs-re-judgments);
- Kyverno, as in [the admission gate example](../reference/examples/admission.md).

The last verdict signed then wins, by the time knock writes in it. Keep the clocks of the signing
machines in step: a reader refuses an image whose last verdict is dated more than 5 minutes ahead of
its own clock.

Signing another verdict does not clear such a refusal, because the date in the future still wins.
Find out who signed it, replace the key if it leaked, then delete that attestation from the registry.
