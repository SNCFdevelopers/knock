# 62. arc42 sections and a LikeC4 model replace `design.md` and Structurizr

Date: 2026-12-09

## Status

Accepted.

Supersedes the Structurizr workspace and its Mermaid exports, kept by the maintenance contract
since the C4 model was introduced.

## Context

knock, regis and uske adopt the ontrack-engineering tracks, whose architecture ADR asks for an
arc42 document, one file per section under `docs/architecture/arc42/`, and a named model tool for
the structure views. knock had the rationale in one `design.md` and the model in a Structurizr
`workspace.dsl`, whose Mermaid exports were refreshed by hand. regis and uske use LikeC4; one tool
across the three repositories means one set of commands and one drift check.

## Decision

- **`design.md` is split into the twelve arc42 sections**, moved and not rewritten. Sections
  with no content yet say so in one line.
- **The model is LikeC4**, in `docs/architecture/model/`, with the same eight views as the
  Structurizr workspace (Landscape, Context, Container, Hexagon, Component and three deployments),
  checked view by view against the old exports.
- **`make views` writes the views into sections 3, 5 and 7** as Mermaid; `make lint` validates the
  model and fails when a section is out of step. The CLI is a devDependency of
  `docs/architecture/package.json`, installed by `make ci-tools` with `npm ci --ignore-scripts`.
- The maintenance contract does not change: a spec that touches an actor, an external system or an
  integration updates the model in the same change.

## Consequences

- No Docker image to render or validate the model, and no hand-refreshed export to forget.
- The Mermaid export shows element titles only, so the technology of a component is in its title.
- Earlier ADRs and specs that cite `workspace.dsl` or `design.md` keep their text; they describe
  what was true when written.
