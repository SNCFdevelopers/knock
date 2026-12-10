# Solution Strategy

## Two paths, one reconcile loop

Every imported tag takes one of two paths, chosen per policy by whether a `transform` is declared:

- **Copy path** (no transform) — `regctl copy` the source image into the destination, then
  **stamp** it with provenance annotations.
- **Rebuild path** (transform present) — render a Dockerfile (`FROM <source@digest>` + each
  transform step's fragment), build & push it through BuildKit, then **stamp** it.

In both paths the transformation is the means; the stamp is the deliverable.
