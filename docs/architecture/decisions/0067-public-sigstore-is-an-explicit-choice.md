# 67. The public Sigstore is an explicit choice

Date: 2026-12-18

## Status

Proposed

Amends [6. SLSA attestation](0006-slsa-attestation.md).

## Context

With the `keyless` signer and blank Fulcio and Rekor URLs, knock signed against the public Sigstore
instance. Each signature wrote the image digest, the signer identity and the OIDC issuer to the public
Rekor log. Anyone can read that log, and nobody can delete an entry. One forgotten variable was enough
to leak what an organization mirrors, and knock said nothing.

## Decision

- **`keyless` needs both URLs.** If `KNOCK_ATTEST_FULCIO_URL` or `KNOCK_ATTEST_REKOR_URL` is blank,
  knock refuses to start, with exit code 3.
- **`KNOCK_ATTEST_PUBLIC_SIGSTORE=true` opts in.** knock then uses the public instance for each blank
  URL. A URL that is set still wins.
- **`kms` and `key` do not change.** A blank URL still means no CA and no log.

A special value such as `KNOCK_ATTEST_FULCIO_URL=public` was rejected: a URL setting would no longer
hold a URL, and the choice would have to be stated twice.

## Consequences

- Breaking for a `keyless` deployment with a blank URL. It sets both URLs, or the opt-in.
- The rule also covers the commands that only verify, such as `knock verify`. They write nothing to
  the log, but they read the same settings.
- With a private Fulcio and a blank Rekor, knock used to write to the public log. It now refuses.
