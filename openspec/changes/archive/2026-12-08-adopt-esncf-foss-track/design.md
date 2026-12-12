Sections arc42 touchées : aucune (`SDR-0003` accepted with `document: ailleurs`; no block, container or deployment boundary moves).

## Context

knock is a private repository in an organization whose governance publishes an npm "track" of ADRs
(`esncf-foss`) that every project going public installs and rules on. knock already rules on one
track, `surdesrails` (`docs/adr/SDR-*.md`, installed from a local path through `package.json`).
The new track is a private package on GitHub Packages.

knock's release workflow is part of the CI baseline shared byte-identical with regis and uske
(ADR 0056); `socle-drift` checks it weekly, and a baseline change is made in regis and copied. All
three repositories are private today. `release.yml` already publishes, on every release, a signed
multi-arch image whose digest carries BuildKit's SPDX SBOM and `mode=max` provenance as OCI
attestations. The GitHub release itself has no asset.

ADR-0004 of the track asks for the SBOM attached to the GitHub release and a SLSA Build level 2
provenance, both produced by the publishing workflow. On the organization's plan, GitHub build
provenance attestations are only offered to public repositories.

## Goals / Non-Goals

**Goals:**

- The track installed, and each of its ADRs ruled with the provenance of each value.
- ADR-0004 met through the shared baseline, so regis and uske gain it in the same move.
- Every gap the pilot finds written where the governance can read it: in the rulings and in the
  proposal's open questions.

**Non-Goals:**

- Running the track's `esncf-foss-check` in CI (deferred: needs a `read:packages` secret).
- Switching commit signing to SSH.
- Writing the governance's authorization ADR, the publication request or the legal request: they
  live in the governance repository and are tracked as tasks, not files here.
- Any change to knock's code, CLI, policy schema or image.

## Decisions

**D1 — Install the track as a pinned npm alias, beside `surdesrails`.**
`npm install --save-dev --save-exact esncf-foss@npm:@sncfdevelopers/esncf-foss@<latest>` with a
project `.npmrc` that maps the scope to `npm.pkg.github.com` and reads `NODE_AUTH_TOKEN`. The alias
is the namespace the governance documents; `--save-exact` because a new track version can change a
question, and the rulings must say which version they answered. *Alternative:* vendoring the ADR
files by hand — rejected, it loses the revision check that tells a ruling it is stale.

**D2 — SBOM from BuildKit, extracted per platform.**
After the build, for each platform of the pushed manifest list,
`docker buildx imagetools inspect <image>@<digest> --format '{{ json (index .SBOM "<platform>").SPDX }}'`
writes the SPDX document to `<repo><suffix>-<version>-<os>-<arch>.sbom.spdx.json`. An empty or
`null` result fails the job before any upload. *Alternatives:* syft or `anchore/sbom-action` —
rejected, a second SBOM can diverge from the one on the image and adds a tool or a pinned action.

**D3 — Upload and attest in the publishing job, only on a release.**
The steps run in `publish`, guarded by `release_created == 'true'`. The job gains
`contents: write` (upload) and `attestations: write` (attest), both scoped to that job. Upload uses
`gh release upload <tag>` **without** `--clobber`, so a re-run fails on existing assets instead of
replacing them. release-please's `tag_name` output is added to the job outputs to name the tag.
*Alternative:* a knock-only `extra-release-assets.yml` on `workflow_run` — rejected, the
provenance would not come from the publishing workflow, and it could race the image build.

**D4 — Attest only when the repository is public.**
`actions/attest-build-provenance` runs on the image digest (`push-to-registry: true`) and on the
SBOM files, guarded by `github.event.repository.visibility == 'public'`. The private repositories
keep working; the level is reached at publication, which ADR-0004 states. *Alternative:* fail
while private — rejected, it would break the three repositories' releases today.

**D5 — The baseline changes in regis first.**
The `release.yml` change is a regis pull request; knock and uske copy the merged file byte for byte.
knock's change lands only once regis has merged it, so `socle-drift` stays green.

**D6 — Rulings record their evidence.**
Each ruling follows the format already used for `SDR-*`: verdict, date, author, and for each trait
value either *observed* with its file or *answered* with the date. `rejected` removes the `traits:`
block and says what stands in for it.

**D7 — `CLAUDE.md` exempts governance metadata from the "generic" rule.**
The rule stays for product code, configuration and user docs; the track package reference, `.npmrc`
scope and `docs/adr/esncf-foss/` are named as governance metadata, like `docs/adr/SDR-*`.

## Risks / Trade-offs

- [CI cannot install the private track] → CI does not run `npm ci`; only a maintainer's workstation
  with a `read:packages` token does. Recorded as an open question for when knock is public.
- [A public repository depends on a private package] → the dependency is a dev dependency, used only
  to rule; a missing token makes `npm install` fail loudly, never silently.
- [`imagetools` template output changes across buildx versions] → the extraction fails closed on an
  empty result; the `setup-buildx-action` version is pinned by digest.
- [The visibility guard lets a private release ship without provenance] → it matches ADR-0004's own
  precondition; the ruling names it.
- [Extra job permissions on the release job] → scoped to `publish`, granted only what upload and
  attestation need; reviewed in `review.md`.
- [Naming departs from ADR-0004 (one file per platform)] → stated in the ruling and carried to the
  governance as a revision.

## Migration Plan

1. Merge the baseline change in regis; copy it to knock (this change) and uske.
2. The next release-please release of knock carries its SBOMs; no backfill of past releases (the
   SBOM of a past release cannot be rebuilt faithfully; ADR-0004 discourages it).
3. Rollback: revert the copied `release.yml` in the three repositories; already attached assets stay.

## Open Questions

- In-force ADR 0056 is unchanged: the baseline evolves through its own rule (change in regis, copy).
  No supersession needed.
- See the proposal's « Questions ouvertes » for the governance-side questions.
