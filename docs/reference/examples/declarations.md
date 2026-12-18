# Declarations for regis

Declares what regis should read about the images a policy places, instead of guessing it.

[`docs/examples/declarations/node.yml`](../../examples/declarations/node.yml)

Run it with a signer configured (`KNOCK_ATTEST_SIGNER`): `uv run knock reconcile docs/examples/declarations`

What to know before you use it:

- **The shape is regis's.** `analyzers.<analyzer>.<field>` is what regis `--meta` takes. knock does not check the names: regis validates them against its analyzers' schemas when it reads them.
- **knock signs them.** Each image it places gets a `https://regis.dev/predicate/declarations/v1` attestation, signed before the image itself. regis trusts it only when cosign verifies it for the signer it is configured with.
- **A change attests again, without placing again.** On the next reconcile, knock reads back the most recent statement on each kept digest. When it differs, knock attests the new one. Removing every declaration attests an empty one, which retracts the old.
- **The import wins, field by field.** A field the import does not declare comes from the policy. An empty value is refused.
- **Registry sources only.** A git-sourced policy refuses `declarations`.
- **Nothing lands on the manifest.** knock writes no `io.regis.*` annotation, and keeps the upstream's: regis reads those as the producer's word.

Decision record: [ADR 0068, the operator declares for regis in a signed attestation](../../architecture/decisions/0068-declarations-attestation.md).
