# Template annotations

Declares annotations for the images a policy places. regis reads them instead of guessing what the image is.

[`docs/examples/template/node.yml`](../../examples/template/node.yml)

Run it: `uv run knock reconcile docs/examples/template`

What to know before you use it:

- **The import wins, key by key.** A key the import does not declare comes from the policy. An import can override a key of the policy, not remove it: an empty value is refused.
- **Two kinds of key are accepted**: `io.regis.*` in lower case, and `org.opencontainers.image.source`, the `https://` URL of the source code. Any other key is refused when the policy is parsed, so a policy cannot overwrite the stamp.
- **With a git source, `org.opencontainers.image.source` is refused.** knock stamps the URL it fetched.
- **The upstream's own `io.regis.*` annotations are dropped.** What regis reads on a placed image comes from the policy only.
- **Changing the template does not update images already placed.** They keep their annotations until their next placement.

Decision record: [ADR 0066, a policy declares annotations in a template](../../architecture/decisions/0066-policy-template-annotations.md).
