# Proposition — knock adopts the `esncf-foss` governance track and rules on it, as the pilot publication

## Why

knock is hosted in an organization whose governance only lets a project go public through an
accepted publication request, and that request expects the project to have installed the
organization's open-source track and ruled on each of its ADRs. That circuit has never been run:
the track's authorization ADR is still to be written, no request has been filed, no committee
exists. knock is the pilot. Its purpose is to **exercise the circuit**, not only to get knock
published: every ADR that does not fit a project shipping an image, and every gap the request
exposes, is a finding to carry back to the governance repository.

## What Changes

- Install the track as a dev dependency under the alias `esncf-foss` (npm, GitHub Packages, a
  project `.npmrc` reading `NODE_AUTH_TOKEN`), next to the existing `surdesrails` track. Its ADRs
  land in `docs/adr/esncf-foss/`.
- Rule on each ADR of the track, recording for every value whether it was observed (with the file)
  or answered (with the date):
  - **ADR-0002, licence: `accepted`**, `license.spdx: Apache-2.0` (observed: `LICENSE`,
    `pyproject.toml`). The runtime image bundles `git` (GPL-2.0): the ADR's third instruction sends
    a reciprocal licence to legal, so a legal opinion is requested and cited in the publication
    request, as written, even though bundling is aggregation.
  - **ADR-0004, SBOM and provenance: `accepted`**, `sbom.format: spdx`,
    `provenance.build_level: 2`. Each GitHub release gets one SPDX SBOM per platform, taken from the
    SBOM BuildKit already attaches to the image, and a signed build provenance attestation. The
    release workflow is a shared baseline file, so this lands in the baseline (regis first), then is
    copied here.
  - **ADR-0005, maintainers and vulnerabilities: `rejected`**, reason: one maintainer. Per the
    governance's authorization issue, a `rejected` track ADR is a request for a derogation. The rest
    of the ADR is still met: `SECURITY.md` gains a first-response delay and the 30-day fix delay for
    a critical vulnerability.
  - **ADR-0007, organization rules: `accepted`**. Commits are signed with GPG, not SSH: the gap is
    stated in the ruling and in the publication request.
- Amend `CLAUDE.md`: the "no organization-specific references" rule exempts governance metadata
  (the track's ADR rulings and its package reference), the same way it already lives with the
  `surdesrails` rulings. The product code, config and user docs stay generic.

## Alternatives écartées

- **Do nothing until the governance writes its authorization ADR**: the circuit would be designed
  in the abstract; a real request is what tells it what to handle.
- **Find a second maintainer before filing**: nobody is available; it would block the pilot on a
  staffing question and hide the derogation path the circuit must learn to handle.
- **Keep the rulings outside knock (in the request issue, or in the private PM repository)**: ADR-0007
  asks the project itself to import and rule on the track; rulings elsewhere would be a second gap.
- **ADR-0004 `rejected`, arguing the image in GHCR already carries SBOM and provenance**: true in
  spirit, but it turns a cheap fix into a derogation; filling the gap is a few workflow steps.
- **A separate SBOM via syft or `anchore/sbom-action`**: a second SBOM can diverge from the one on
  the image, and adds a step or a dependency.
- **A knock-only `extra-release-assets.yml`**: keeps the baseline intact, but the provenance would no
  longer come from the workflow that publishes, as ADR-0004 asks.
- **A single SBOM (amd64) to match ADR-0004's file name**: leaves arm64 undocumented; the naming gap
  is a finding for the track instead.
- **Switch commit signing to SSH now**: declined; the gap is reported rather than fixed.
- **Run `esncf-foss-check` in knock's CI**: it needs a `read:packages` secret for a private package,
  coupling a soon-public repository's CI to a private one. Deferred.

## Conception

`design` is due: a new external dependency (the private track package and its registry), and a
cross-repository change to the shared release baseline.

## Revue

`review` is due: it touches an attack surface — the release workflow's permissions
(`attestations: write`) and what the published release carries.

Objectif qualité : aucun déclaré (arc42 absent ou sans objectifs qualité)

## Capabilities

### New Capabilities

- `release-artifacts`: what every knock GitHub release carries beside its image — one SPDX SBOM per
  platform and a signed build provenance attestation — how they are named, and that they are never
  replaced after publication.

### Modified Capabilities

<!-- none: image signing and the image's own attestations are unchanged -->

## Impact

- Files: `package.json`, `package-lock.json`, `.npmrc` (new), `docs/adr/esncf-foss/*.md` (new),
  `SECURITY.md`, `CLAUDE.md`, `.github/workflows/release.yml` (copied from the baseline).
- Other repositories: a pull request in regis to evolve the shared `release.yml`, then the same copy
  in uske; in the governance repository, a hand-written publication request issue and a legal-opinion
  request, both out of this repository.
- No change to knock's code, CLI, policy schema or image.
- Until knock is public, GitHub build provenance attestations are not available on the
  organization's plan for a private repository: level 2 is reached at publication, as ADR-0004 says.

## Passes

- Cadrage, passe 1 sur 5 : organization references in knock; ADR-0004 verdict.
- Cadrage, passe 2 sur 5 : SBOM source; commit signing; check in CI; rest of ADR-0005.
- Cadrage, passe 3 sur 5 : where the release change lands (baseline); one SBOM per platform.

## Questions ouvertes

- Who rules on the derogation for ADR-0005 while the committee does not exist?
- Does the GPG-signed history satisfy ADR-0007, or does the committee require SSH going forward?
- Should the track's checks run in knock's CI once knock is public (needs a `read:packages` token)?
- ADR-0004 names one SBOM file per release; a multi-platform image needs one per platform. To be
  carried to the governance repository as a revision.
- Found during apply (2026-12-08): the governance's install guide fails on npm 12 —
  `allow-remote=none` refuses the aliased package; `--registry=https://npm.pkg.github.com` on the
  command works without changing the setting.
- Found during apply: the released track 0.3.0 carries ADR-0002 and ADR-0007 only; the rulings on
  ADR-0004 (`accepted`) and ADR-0005 (`rejected`) wait for the next track version.
- Found during apply: an image SBOM leaves 646 of 708 components without an SPDX licence (616 Go
  modules from bundled binaries). ADR-0004's point 5 is not met by an image SBOM as it stands.
