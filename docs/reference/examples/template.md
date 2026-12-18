# Template annotations

Declares the source code URL of the images a policy places.

[`docs/examples/template/node.yml`](../../examples/template/node.yml)

Run it: `uv run knock reconcile docs/examples/template`

What to know before you use it:

- **The import wins, key by key.** A key the import does not declare comes from the policy. An import can override a key of the policy, not remove it: an empty value is refused.
- **One key is accepted**: `org.opencontainers.image.source`, the `https://` URL of the source code. Any other key is refused when the policy is parsed, so a policy cannot overwrite the stamp.
- **With a git source, the key is refused.** knock stamps the URL it fetched.
- **Changing the template does not update images already placed.** They keep their annotations until their next placement.
- **What regis reads goes elsewhere.** Declare it in [`declarations`](declarations.md), which knock signs.

Decision record: [ADR 0066, a policy declares annotations in a template](../../architecture/decisions/0066-policy-template-annotations.md).
