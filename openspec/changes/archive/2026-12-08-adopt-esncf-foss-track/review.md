# Review

## Grilles retenues

- **Contrôle**: the release workflow gains write permissions and decides what a published release
  carries; ADR-0004 makes those artifacts a gate for consumers (`gh attestation verify`).
- **Ingénierie** (by hand): the change spans three repositories through the shared baseline.
  `/plan-eng-review` was not run (an expert skill, not requested); this grid stands in for it.

## Findings et traitement

| # | Grille · dimension | Finding | Sévérité | Traitement |
| --- | --- | --- | --- | --- |
| 1 | Contrôle · permissions | `publish` gains `contents: write` and `attestations: write` on every push to `main`, not only on a release. | moyenne | Accepted: the job only runs on `push` to `main` (no pull request code); the write steps are guarded by `release_created`. A job split was weighed and rejected: it would need the digest across jobs for no gain. Task 3.2 asserts the guards. |
| 2 | Contrôle · fail-closed | An SBOM missing for one platform could ship a partial set. | haute | Fixed in design D2 and the spec: extraction fails on an empty or `null` result before any upload. |
| 3 | Contrôle · immutability | `gh release upload --clobber` would let a re-run replace a published SBOM. | haute | Fixed in D3: no `--clobber`; a re-run fails on existing assets. |
| 4 | Contrôle · provenance | While private, releases ship without provenance. | moyenne | Accepted: ADR-0004's own precondition; stated in the ruling. The guard reads the repository's visibility, so publication turns it on with no edit. |
| 5 | Contrôle · licences | ADR-0004 point 5 wants licences as SPDX identifiers in the SBOM; BuildKit's scanner may leave some components without one. | moyenne | Task 3.4 inspects the first real SBOM; gaps go to the ruling and to the open questions, not to a second generator. |
| 6 | Ingénierie · window | release-please creates the release before the image is built: the release is visible for a few minutes without its SBOMs. | basse | Accepted; ADR-0004 asks that the release not be *published without* them, and the workflow fails loudly if they never arrive. |
| 7 | Ingénierie · cross-repo | knock's copy must not land before regis merges, or `socle-drift` goes red. | moyenne | Ordered in tasks: group 3 starts only after the regis PR is merged. |
| 8 | Ingénierie · dependency | A soon-public repository depends on a private dev package; a contributor without a token cannot `npm install`. | basse | Accepted: dev-only, used to rule; nothing in `make` runs npm. `CLAUDE.md` says so. |

## Critère d'achèvement

Findings 2 and 3 are fixed in the design and the spec; 1, 5 and 7 have a task that checks them;
4, 6 and 8 are accepted with their reason written in the rulings or `CLAUDE.md`.
