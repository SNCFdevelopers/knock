# Plan — adopt-esncf-foss-track

> **For agentic workers:** use superpowers:executing-plans (or subagent-driven-development) task by
> task. Group 3 starts only once the regis pull request of group 2 is merged (review finding 7).

**Goal:** knock installs the `esncf-foss` track, rules on its four ADRs, and its releases carry
per-platform SPDX SBOMs and (once public) signed provenance, through the shared CI baseline.

**Architecture:** npm dev dependency beside `surdesrails`; rulings as Markdown frontmatter under
`docs/adr/esncf-foss/`; release assets added to the baseline `release.yml` in regis, copied here.

**Tech stack:** npm + ontrack, GitHub Packages, GitHub Actions, `docker buildx imagetools`,
`gh release upload`, `actions/attest-build-provenance`.

## Plan de documentation

| Chemin | Quadrant | Destinataire | Geste |
| --- | --- | --- | --- |
| `docs/adr/esncf-foss/ADR-0002-choix-licence.md`, `ADR-0004-*.md`, `ADR-0005-*.md`, `ADR-0007-*.md` | — | the governance committee and knock's agents | créées (arrive with the track, then ruled) |
| `SECURITY.md` | — | a person reporting a vulnerability | modifiée (first-response delay, critical fix delay) |
| `CLAUDE.md` | — | agents working on knock | modifiée (governance metadata exempt from the "generic" rule; the private dev dependency) |
| `docs/architecture/decisions/0061-rule-on-the-esncf-foss-governance-track.md` | explication | knock maintainers | créée (thin ADR, links to this change) |

## ADR

- Relus au frontmatter : `docs/architecture/decisions/0001` to `0060` (the repository's ADR folder;
  there is no top-level `adr/`). `docs/adr/SDR-*` are track rulings, not repository ADRs.
- Relus au corps : `0056-adopt-the-common-ci-socle` (the release workflow is a baseline file changed
  in regis and copied — governs D5); `0018-publish-image-ghcr` (superseded in part by 0056; the
  image's SBOM and provenance attestations stay as they are).
- Créés : `docs/architecture/decisions/0061-rule-on-the-esncf-foss-governance-track.md`, written in
  task 4.3 — the durable commitment that knock rules on the organization's governance track and
  that its rulings are governance metadata, exempt from the "generic" rule. No supersession.

## 1. Install the track

Implementation note (2026-12-08): knock keeps method tooling local — `package.json`,
`package-lock.json` and `node_modules/` are in `.git/info/exclude` since `surdesrails` was posed;
only rulings are committed. The track follows the same rule: `.npmrc` is local too, and only
`docs/adr/esncf-foss/` is committed. knock has no `ontrack`; the ADRs are copied from the package.
The published track 0.3.0 carries ADR-0002 and ADR-0007 only; ADR-0004 and ADR-0005 are on the
governance repository's `main`, unreleased, so their rulings wait for the next track version.

- [x] 1.1 `gh auth status` lists `write:packages` (which includes `read:packages`).
- [x] 1.2 Create the local `.npmrc` (scope `@sncfdevelopers` → `https://npm.pkg.github.com`, token
  from `NODE_AUTH_TOKEN`) and add `/.npmrc` to `.git/info/exclude`.
- [x] 1.3 Install pinned: `npm install --save-dev --save-exact --registry=https://npm.pkg.github.com esncf-foss@npm:@sncfdevelopers/esncf-foss@0.3.0`.
  The `--registry` flag is required on npm 12: without it, `allow-remote=none` (npm 12's default)
  refuses the aliased package as a "remote" tarball. The setting itself is not changed. Finding for
  the governance install guide.
- [x] 1.4 Copy `node_modules/esncf-foss/adr/*.md` to `docs/adr/esncf-foss/`. Expected:
  `ADR-0002-choix-licence.md` and `ADR-0007-hebergement-dans-l-organisation.md`, `status: proposed`.
- [x] 1.5 Commit with group 4 (the rulings are the only tracked files of this group).

## 2. Evolve the release baseline in regis

- [x] 2.1 In a regis branch (`feat/release-sbom-assets`), edit `.github/workflows/release.yml`:
  add `tag_name: ${{ steps.release.outputs.tag_name }}` to the `release-please` job outputs.
- [x] 2.2 In the `publish` job, add `contents: write` and `attestations: write` to its
  `permissions:` block, each with a comment naming the step that needs it.
- [x] 2.3 After the smoke test step, add the extraction step, guarded by
  `if: needs.release-please.outputs.release_created == 'true'`:
  ```yaml
      - name: Extraire les SBOM SPDX de l'image, une par plateforme
        if: needs.release-please.outputs.release_created == 'true'
        env:
          IMAGE: ${{ steps.name.outputs.image }}
          DIGEST: ${{ steps.build.outputs.digest }}
          VERSION: ${{ needs.release-please.outputs.version }}
          SUFFIX: ${{ matrix.image.suffix }}
        run: |
          set -euo pipefail
          mkdir -p sbom
          for platform in linux/amd64 linux/arm64; do
            out="sbom/${GITHUB_REPOSITORY#*/}${SUFFIX}-${VERSION}-${platform/\//-}.sbom.spdx.json"
            docker buildx imagetools inspect "$IMAGE@$DIGEST" \
              --format "{{ json (index .SBOM \"$platform\").SPDX }}" > "$out"
            jq -e '.spdxVersion' "$out" > /dev/null || { echo "SBOM manquant pour $platform"; exit 1; }
          done
  ```
- [x] 2.4 Add the attestation step, guarded by both the release and
  `github.event.repository.visibility == 'public'`:
  ```yaml
      - name: Attester la provenance de l'image et des SBOM
        if: needs.release-please.outputs.release_created == 'true' && github.event.repository.visibility == 'public'
        uses: actions/attest-build-provenance@<sha pinned by Renovate> # v3
        with:
          subject-name: ${{ steps.name.outputs.image }}
          subject-digest: ${{ steps.build.outputs.digest }}
          push-to-registry: true
      - name: Attester la provenance des SBOM
        if: needs.release-please.outputs.release_created == 'true' && github.event.repository.visibility == 'public'
        uses: actions/attest-build-provenance@<same sha> # v3
        with:
          subject-path: sbom/*.sbom.spdx.json
  ```
  Pin the action by full commit SHA, as every other action in the file (look it up with
  `gh api repos/actions/attest-build-provenance/releases/latest --jq .tag_name` then
  `gh api repos/actions/attest-build-provenance/git/ref/tags/<tag> --jq .object.sha`).
- [x] 2.5 Add the upload step, release-guarded, **without** `--clobber`:
  ```yaml
      - name: Joindre les SBOM à la release
        if: needs.release-please.outputs.release_created == 'true'
        env:
          GH_TOKEN: ${{ github.token }}
          TAG: ${{ needs.release-please.outputs.tag_name }}
        run: gh release upload "$TAG" sbom/*.sbom.spdx.json
  ```
- [x] 2.6 (actionlint passes; zizmor is not installed on this workstation, so it was not run) Lint: `actionlint .github/workflows/release.yml` and `zizmor .github/workflows/release.yml`
  in regis. Expected: no error; any zizmor finding on the new permissions is answered in the PR.
- [x] 2.7 Opened as SNCFdevelopers/regis#908. Open the regis PR titled `feat(ci): release carries per-platform SBOMs and provenance`,
  linking this change and ADR-0004 of the track. Merge is the maintainer's, not the agent's.

## 3. Copy the baseline into knock and uske

- [x] 3.1 Once 2.7 is merged: `cp ../regis/.github/workflows/release.yml .github/workflows/release.yml`
  in knock. `cmp ../regis/.github/workflows/release.yml .github/workflows/release.yml` prints nothing.
- [x] 3.2 Assert the guards (review finding 1): `grep -c "release_created == 'true'" .github/workflows/release.yml`
  counts the three new steps plus the existing tag lines; `grep -n "clobber" .github/workflows/release.yml`
  prints nothing.
- [x] 3.3 (knock: d067565; uske: SNCFdevelopers/uske#76) Commit in knock: `git commit -m "feat(ci): release carries per-platform SBOMs and provenance"`.
  Same copy and commit in uske, in its own branch and PR.

## 4. Rule on the track

- [x] 4.1 Rule each ADR in `docs/adr/esncf-foss/`, following the `SDR-*` ruling format (verdict,
  `date: 2026-12-08`, `authors: [Tristan Rivoallan]`, a *Ruling* paragraph naming the evidence):
  - ADR-0002 `accepted`, `license.spdx: Apache-2.0` — observed: `LICENSE`, `pyproject.toml`
    (`license = "Apache-2.0"`). Name the bundled `git` (GPL-2.0) and the legal-opinion request (task 5.2).
  - ADR-0004 and ADR-0005: not in track 0.3.0. Their verdicts (0004 `accepted`, 0005 `rejected`,
    answered 2026-12-08) are recorded in the proposal and applied when the track releases them.
  - ADR-0007 `accepted`, `hosting.organization: SNCFdevelopers`, `hosting.workflow_permissions: read`
    — observed: every workflow declares `permissions:`. `hosting.commit_signing`: write the gap —
    commits are GPG-signed (`git config commit.gpgsign` is `true`, no `gpg.format`), not SSH.
- [x] 4.2 (knock has no `ontrack`; ADR-0007's own `check` command was run and passes) Run `npx ontrack check` (or the command the track documents for checking rulings).
  Expected: the four rulings parse; ADR-0005 without `traits:` passes. If ADR-0007's
  `commit_signing` value is refused by the schema, leave it out and keep the gap in the prose.
- [x] 4.3 Write `docs/architecture/decisions/0061-rule-on-the-esncf-foss-governance-track.md`
  (Date, Status: Accepted, Context, Decision, Consequences; links to this change). Short.
- [x] 4.4 Edit `SECURITY.md`: add a first-response delay (state the number of working days chosen
  by the maintainer) and "a critical vulnerability (CVSS `CRITICAL`) is fixed within 30 days of
  being acknowledged, when a fix is possible".
- [x] 4.5 Edit `CLAUDE.md` line "keep it generic": add that governance metadata — the
  `esncf-foss` track package, `.npmrc` scope and `docs/adr/esncf-foss/` — is exempt, like
  `docs/adr/SDR-*`, and that the track is a private dev dependency nothing in `make` needs.
- [x] 4.6 `make lint`. Expected: exit 0 (no Python changed; checks docs links).
- [x] 4.7 Commit: `git commit -m "docs(docs): rule on the esncf-foss governance track"`.

## 5. Governance side (outside this repository)

Moved to « Suites après fusion » below.


## 6. Close

- [x] 6.1 `openspec validate adopt-esncf-foss-track --type change --strict`. Expected: valid.
- [x] 6.2 `openspec archive adopt-esncf-foss-track --yes`, in the same branch, last.

## Suites après fusion

Archived on 2026-12-08 with these left open by decision (answered 2026-12-08): they need the
merged pull request, a knock release, or the maintainer's own action in the governance repository.

- [ ] 3.4 (pre-checked 2026-12-08 on the 0.19.0 image: two SPDX-2.3 files, 708 packages each, 646 without an SPDX licence, 616 of them Go modules from bundled binaries) After knock's next release, check the spec scenarios:
  `gh release view v<version> --json assets --jq '.assets[].name'` lists
  `knock-<version>-linux-amd64.sbom.spdx.json` and `knock-<version>-linux-arm64.sbom.spdx.json`;
  `jq '[.packages[] | select(.licenseConcluded == "NOASSERTION" and .licenseDeclared == "NOASSERTION")] | length' <file>`
  gives the count of components without an SPDX licence (review finding 5) — write it in the
  ADR-0004 ruling.
- [x] 5.1 (SNCFdevelopers/gouvernance#119) In `SNCFdevelopers/gouvernance`, open the publication request issue by hand: the four
  verdicts with links, the gaps (ADR-0005 derogation, ADR-0007 GPG signing, ADR-0004 per-platform
  naming, git GPL-2.0), and that the requester also contributes to the governance.
- [x] 5.2 (comment on #119) Open the legal-opinion request for the bundled `git` (GPL-2.0), and cite it in 5.1.
- [x] 5.3 Copy the proposal's « Questions ouvertes » into the request issue.
