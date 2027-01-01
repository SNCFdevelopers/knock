# Gate a promotion or CI step with knock verify

`knock verify <ref>` is a **read-only gate**: it reads the facts that `attach` and `reconcile`
already placed on a digest (signed verdict, provenance stamp, SBOM referrer) and
gives a single pass/fail answer. Exit 0 = every required fact passes. Exit 1 = at least one
does not. It never scans, never writes, and never mutates the registry.

> [!NOTE]
> **The division of labour**
>
> `reconcile --apply-plan` and `promote` **write** the verdict; `attach --fail-on` writes the scan threshold's result.
> `verify` **reads** it.
> The gate lives at the point where a promotion or a CI step needs a binary answer; the scan itself
> lives upstream where the scanner runs.

## 1. What `verify` checks

Without `--require`, `verify` checks the two facts a reader needs together:

| Check | What it proves | What it does not prove |
|---|---|---|
| `image-signature` | knock **admitted** this digest: placed on an accepted verdict, signed by the admission signer alone | that the verdict still holds: a signature is never removed |
| `verdict` | the **last judgment** of this digest names this repository and says `PASSED`, on findings younger than `--max-age` | that knock admitted it: the signer of re-judgments can sign it too |

```bash
knock verify registry.example.com/lib/redis@sha256:abc…
```

```text
✓ verdict: verdict PASSED (REGIS_TIER_GOLD), reached 3600s ago
✓ image-signature: verified image signature (admitted)
verify PASS
```

An image that was never admitted fails the first check, even with a `PASSED` from the orchestrator.
An admitted image whose last verdict is `FAILED` fails the second. So does an admitted image that
somebody copied under another name, because its verdict names the repository it was admitted in:

```text
✗ verdict: verdict names registry.example.com/lib/redis, not registry.example.com/lib/nginx
✓ image-signature: verified image signature (admitted)
verify FAIL
```

Only `verdict` and `scan-threshold` carry a name. `--require image-signature` alone accepts that copy.

`--require` replaces these two checks with the facts you name. `--require verdict` alone is still
possible: it then says nothing about the admission.

| `--require` value | Source | Trust |
|---|---|---|
| `verdict` | the **signed** regis verdict, a SLSA VSA (`https://slsa.dev/verification_summary/v1`) | **signature-verified** via cosign; the last one signed must say `PASSED`, on findings (`timeVerified`) younger than `--max-age`, and not be dated in the future |
| `scan-threshold` | the signed result of `knock attach --fail-on`, a SLSA VSA whose policy is the severity | as `verdict`: the last one signed of its kind must say `PASSED` and be younger than `--max-age` |
| `stamp` | manifest annotations | **presence** of `{KNOCK_LABEL_PREFIX}.artifact.type` |
| `sbom` | OCI referrers | **presence** of an SPDX or CycloneDX referrer |
| `image-signature` | the artifact's own cosign signature, placed by `reconcile --apply-plan` or `promote` for `admit: true` policies | **signature-verified** via `cosign verify`; the claim type must be `https://sigstore.dev/cosign/sign/v1` |
| `exception` | the signed exception of a person who placed the image despite its verdict, an in-toto SCAI report (`https://in-toto.io/attestation/scai/v0.3`) | **signature-verified** via cosign; it must say who decided, why and when. `--max-age` does not apply |

A scan threshold is not a verdict: a VSA counts as `verdict` only when `inputAttestations` names a
regis report (`https://regis.dev/predicate/report/v1`). Neither kind can hide or replace the other.

Use `--require verdict,scan-threshold,stamp,sbom,image-signature` to require these five; any comma-separated
subset is valid.

`exception` answers another question: did a person decide to place this image? An image placed by
exception is not admitted, so `verdict` and `image-signature` fail on it. Run `exception` alone to
tell it from an image placed without any decision:

```bash
knock verify registry.example.com/lib/redis@sha256:abc… --require exception
```

```text
✓ exception: placed by exception, not admitted: jane.doe@example.com on 2026-10-10T16:13:29+00:00: Blocking an incident; the fixed release is due next week.
verify PASS
```

> [!CAUTION]
> **An attestation is not an admission**
>
> With cosign v3, an image signature and an attestation are stored as the same referrer type, and a
> bare `cosign verify` **accepts an image that only carries attestations**. Every image knock places
> is attested, so every one of them passes a bare `cosign verify`. `image-signature` checks the
> claim type so that only an admitted image passes (ADR 0050). An enforcer outside knock must make
> the same distinction.

> [!NOTE]
> **A placed skill is not admitted**
>
> Nothing judges a git-sourced skill today, so knock places and stamps it without signing it
> (ADR 0072). Only `--require stamp` applies to it: `image-signature`, `sbom` and `verdict` fail
> closed.

## 2. Gate a CI step on a signed scan result

An image admitted by `reconcile --apply-plan` or `promote` already carries its verdict. For a CI scan, judge
it with `knock attach --fail-on`, then call `knock verify` to gate the next step:

```bash
# 1. Scan (run your scanner; example with Trivy)
trivy image --format sarif --output scan.sarif.json registry.example.com/lib/redis@sha256:abc…

# 2. Attach and judge (sign and publish the result — needs KNOCK_ATTEST_SIGNER)
export KNOCK_ATTEST_SIGNER=keyless
export KNOCK_ATTEST_FULCIO_URL=https://fulcio.corp
export KNOCK_ATTEST_REKOR_URL=https://rekor.corp
knock attach registry.example.com/lib/redis@sha256:abc… --report scan.sarif.json --fail-on high

# 3. Gate (exit 0 = pass, 1 = fail)
knock verify registry.example.com/lib/redis@sha256:abc… \
  --require scan-threshold \
  --max-age 7d
```

The gate fails closed on anything missing or unverifiable: no result, an unverifiable
signature, a result older than `--max-age` or dated in the future, or a last result that says `FAILED` all produce
exit 1. Neither a verdict nor a scan result has an expiry field: `--max-age` is the reader's rule.

"In the future" means more than 5 minutes ahead of the clock of the machine that runs `verify`. This
tolerance covers clocks that disagree, and is not a setting.

## 3. Wire it as a Kargo `AnalysisTemplate`

[Kargo](https://kargo.io) runs an `AnalysisTemplate` as a promotion gate. Add `knock verify` as
a job-based analysis to block a promotion when the image was not admitted, or when its verdict is absent, stale, or failed:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: AnalysisTemplate
metadata:
  name: knock-scan-gate
spec:
  args:
    - name: image-ref     # the fully-qualified digest from the Kargo freight
  metrics:
    - name: scan-gate
      provider:
        job:
          spec:
            backoffLimit: 0
            template:
              spec:
                restartPolicy: Never
                containers:
                  - name: gate
                    image: ghcr.io/sncfdevelopers/knock:latest
                    args:
                      - verify
                      - "{{args.image-ref}}"
                      - --max-age=7d
                    env:
                      - name: KNOCK_ATTEST_SIGNER
                        value: keyless
                      - name: KNOCK_ATTEST_FULCIO_URL
                        value: https://fulcio.corp
                      - name: KNOCK_ATTEST_REKOR_URL
                        value: https://rekor.corp
                      - name: KNOCK_ATTEST_VERIFY_IDENTITY
                        valueFrom:
                          secretKeyRef:
                            name: knock-attest
                            key: verify-identity
                      - name: KNOCK_ATTEST_VERIFY_OIDC_ISSUER
                        valueFrom:
                          secretKeyRef:
                            name: knock-attest
                            key: verify-oidc-issuer
                      - name: KNOCK_REGISTRIES
                        valueFrom:
                          secretKeyRef:
                            name: knock-registries
                            key: registries
```

Pass `{{args.image-ref}}` as a pinned digest reference (`registry/image@sha256:…`) from the
Kargo freight so the gate is always digest-bound, never tag-based.

## 4. Keyless vs key/KMS verification

`knock verify` inherits the same signer config as `knock attach`, selecting the verification
mode from `KNOCK_ATTEST_SIGNER`.

### Keyless (Sigstore / Fulcio)

```bash
export KNOCK_ATTEST_SIGNER=keyless
export KNOCK_ATTEST_FULCIO_URL=https://fulcio.corp
export KNOCK_ATTEST_REKOR_URL=https://rekor.corp
export KNOCK_ATTEST_VERIFY_IDENTITY=https://github.com/your-org/.github/workflows/sign.yml@refs/heads/main
export KNOCK_ATTEST_VERIFY_OIDC_ISSUER=https://token.actions.githubusercontent.com

knock verify registry.example.com/lib/redis@sha256:abc…
```

`KNOCK_ATTEST_VERIFY_IDENTITY` and `KNOCK_ATTEST_VERIFY_OIDC_ISSUER` scope the trust to the
specific workflow and issuer that signed the attestation. Without them, cosign applies its
default certificate-identity check.

> [!IMPORTANT]
> `keyless` needs both URLs, even to verify only: knock reads the signer config as one block. If the
> signatures come from the public Sigstore, set `KNOCK_ATTEST_PUBLIC_SIGSTORE=true` instead. Verifying
> writes nothing to its log.

### Key or KMS

```bash
export KNOCK_ATTEST_SIGNER=key
export KNOCK_ATTEST_KEY_REF=/etc/knock/cosign.pub   # or a KMS URI

knock verify registry.example.com/lib/redis@sha256:abc…
```

In key mode, `KNOCK_ATTEST_KEY_REF` points at the public key (file path or KMS reference
understood by cosign). The transparency-log check is skipped automatically when using a key
(`--insecure-ignore-tlog` is set internally), so air-gapped setups work without a Rekor instance.

### Trust the key that signs re-judgments

An orchestrator that judges placed images again signs with its own key (see
[Sign the verdict of a re-judgment](sign-a-rejudgment.md)). Name it, or `verify` does not see its
refusals:

```bash
export KNOCK_ATTEST_VERDICT_SIGNERS='[{"key": "/etc/knock/orchestrator.pub"}]'
# keyless: [{"identity": "^https://github.com/your-org/", "oidc_issuer": "https://token.actions.githubusercontent.com"}]
```

The list adds to `KNOCK_ATTEST_SIGNER` for `verdict` and `scan-threshold`. It never counts for
`image-signature`. A listed signer that cannot be read, such as a missing key file, is an error
(exit 2): its verdict may be the refusal.

### Read a replicated registry

A registry that replicates another one serves the same verdicts under another name, so `verify`
refuses them. Declare what the replica stands for:

```bash
export KNOCK_VERIFY_REMAP_IDENTITY='[
  {"prefix": "mirror.example.com/cache", "signed_prefix": "registry.example.com"}
]'

# accepts a verdict that names registry.example.com/lib/redis
knock verify mirror.example.com/cache/lib/redis@sha256:abc…
```

Each value is a host, a namespace or a repository. The rest of the name must still match: a `redis`
copied over `nginx` is refused in the replica too. This is the `remapIdentity` rule of
[containers-policy.json](https://manpages.debian.org/bookworm/golang-github-containers-image/containers-policy.json.5).

## 5. Roster-driven authentication

`knock verify` uses the same `KNOCK_REGISTRIES` roster as all other commands.

```bash
export KNOCK_REGISTRIES='{
  "prod": {
    "host": "registry.example.com",
    "username": "robot$knock",
    "password": "s3cr3t"
  }
}'

# host-match: knock finds the roster entry for registry.example.com automatically
knock verify registry.example.com/lib/redis@sha256:abc…

# --registry override: force a specific roster entry
knock verify registry.example.com/lib/redis@sha256:abc… --registry prod
```

With no `--registry` and no matching roster entry, `verify` falls back to ambient regctl config
(the same behaviour as `attach`).

## 6. Machine-readable output

`--output json` emits a structured object instead of the default human-readable lines, useful
for downstream parsing in CI pipelines:

```bash
knock verify registry.example.com/lib/redis@sha256:abc… \
  --require verdict,stamp,sbom \
  --output json
```

```json
{
  "passed": false,
  "requirements": [
    {"requirement": "verdict",   "passed": true, "detail": "verdict PASSED (REGIS_TIER_GOLD), reached 3600s ago"},
    {"requirement": "stamp",     "passed": true, "detail": "knock stamp present"},
    {"requirement": "sbom",      "passed": false, "detail": "no SBOM referrer"}
  ]
}
```

The exit code is always independent of `--output`: exit 0 when all requirements pass, exit 1
when any fails.

## 7. Exit-code contract

| Exit | Meaning |
|------|---------|
| `0`  | all required facts pass |
| `1`  | at least one required fact breached, or fail-closed (attestation missing, unverifiable, stale, or unparseable) |
| `2`  | operational failure (registry unreachable, cosign binary absent, verification key missing, auth error) |
| `3`  | invalid config (`--require` value unknown, `--max-age` unparseable, roster entry not found) |

Gate-1 is always a clean answer, never an unexpected crash. The tool is fail-closed: a missing
or unverifiable attestation is a gate failure (exit 1), not an error (exit 2).

## 8. Limiting scope

The default checks need `KNOCK_ATTEST_SIGNER` configured, and so do `--require verdict`, `scan-threshold`,
`image-signature` and `exception`; `--require stamp` and
`--require sbom` do not (they are presence checks, not signature verifications).

`--require stamp` also needs a non-empty `KNOCK_LABEL_PREFIX` (the default is `io.knock`).
With an empty prefix, knock emits only generic OCI annotation keys and there is no knock sentinel
key to check, so the requirement will always fail.
