# Solution Strategy

## Two paths, one reconcile loop

Every imported tag takes one of two paths. The policy chooses, by declaring a `transform` or not. A
remediation order in an approved plan also takes the rebuild path, even on a policy that only copies:

- **Copy path** (no transform, no order) — `regctl copy` the source image into the destination, then
  **stamp** it with provenance annotations.
- **Rebuild path** (transform or order present) — render a Dockerfile (`FROM <source@digest>` + each
  transform step's fragment, then each ordered remediation step's), build & push it through BuildKit, then **stamp** it.

In both paths the transformation is the means; the stamp is the deliverable.
