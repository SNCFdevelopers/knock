# 61. Rule on the organization's governance track, as the pilot publication

Date: 2026-12-08

## Status

Accepted.

Builds on [56. Adopt the common CI socle](0056-adopt-the-common-ci-socle.md) (the release workflow
changes in regis and is copied here).

## Context

knock is a private repository in an organization that lets a project go public only through an
accepted publication request. That request expects the project to have installed the
organization's open-source governance track, `esncf-foss`, and ruled on each of its ADRs. The
circuit had never been run; knock is its pilot. Full reasoning: the OpenSpec change
`adopt-esncf-foss-track`.

knock's rule "keep it generic — no organization-specific references" was written for the product:
code, configuration and user docs. The track's rulings name the organization by design.

## Decision

- **knock rules on the `esncf-foss` track, like it rules on `surdesrails`.** The package and its
  `.npmrc` stay local (`.git/info/exclude`); only the rulings under `docs/adr/esncf-foss/` are
  committed. Each ruling records whether each value was observed (with its file) or answered (with
  its date), and states every gap instead of hiding it.
- **Governance metadata is exempt from the "generic" rule.** The rulings may name the organization;
  the product code, configuration and user docs stay generic.
- **A track ADR knock cannot meet is ruled `rejected`, with its reason.** In the governance's
  circuit, that is a request for a derogation.

## Consequences

- The first rulings (2026-12-08): ADR-0002 licence `accepted` (`Apache-2.0`; the bundled `git`
  under GPL-2.0 goes to legal), ADR-0007 organization rules `accepted` (GPG signing, not SSH, is a
  stated gap). ADR-0004 and ADR-0005 are not yet in a released track version.
- Releases carry per-platform SPDX SBOMs, and signed provenance once public, through the baseline
  (regis#908).
- Installing the track on npm 12 needs `--registry=https://npm.pkg.github.com` on the command:
  `allow-remote=none` refuses the aliased package otherwise.
