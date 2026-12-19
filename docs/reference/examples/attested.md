# Attested rebuild

The same hardening rebuild as [`hardened/`](hardened.md), but with attestation enabled: the output carries two SLSA provenances: BuildKit's, in the image index, and knock's, signed and attached as an OCI referrer to the digest, with build type `https://knock.dev/buildtypes/transform/v1`. See [Transforms & signed attestations](../../explanation/attestations.md) for the full walkthrough, and [Rebuild and harden](../../how-to/rebuild-and-harden.md) for step-by-step instructions.

[`docs/examples/attested/redis.yml`](../../examples/attested/redis.yml)

Run it: `uv run knock reconcile docs/examples/attested` — needs `buildctl` + `cosign` on `PATH`, `KNOCK_ATTEST_SIGNER` set, and the rebuild config from the [hardened example](hardened.md).
