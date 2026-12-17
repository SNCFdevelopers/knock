# Design

## D1. A template, not an identity block

knock copies keys and does not learn what regis reads. A new regis input needs no schema change.
The shape is the one a Kubernetes Deployment uses for the metadata of what it creates. The policy's
own `metadata` describes the policy.

## D2. An allowlist, checked when the policy is parsed

A list of refused keys would let a policy claim a key knock starts stamping later. The stamp prefix
is configuration, and the policy model does not know it. An allowlist refuses every prefix without
asking. The one overlap left, a stamp prefix under `io.regis`, is refused in the configuration.

The stamp is also written over the template, so a mistake in the list cannot forge a stamped key.

## D3. `image.source` is declared or absent

knock does not know the source code URL of an image, so it writes none. This is the rule ADR 0020
set for `.revision`. Two cases differ:

- **A copied image** keeps the value its upstream manifest declares. `regctl image mod` adds
  annotations and keeps the others.
- **A git source** still gets the URL knock fetched. A template that sets the key is refused there.

## D4. No new placement

The plan compares digests and the transform version. A template is in neither, so editing it alone
places nothing.
