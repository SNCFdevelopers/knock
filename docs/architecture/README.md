# knock architecture

The architecture document follows [arc42](https://arc42.org), one file per section under
[`arc42/`](arc42/01-introduction-and-goals.md):

1. [Introduction and Goals](arc42/01-introduction-and-goals.md)
2. [Architecture Constraints](arc42/02-constraints.md)
3. [Context and Scope](arc42/03-context-and-scope.md): Landscape and Context views
4. [Solution Strategy](arc42/04-solution-strategy.md)
5. [Building Block View](arc42/05-building-block-view.md): Hexagon, Container and Component views
6. [Runtime View](arc42/06-runtime-view.md)
7. [Deployment View](arc42/07-deployment-view.md): Greenfield, Brownfield and Showcase views
8. [Cross-cutting Concepts](arc42/08-cross-cutting-concepts.md)
9. [Architecture Decisions](arc42/09-architecture-decisions.md): the ADRs are in [`decisions/`](decisions/)
10. [Quality Requirements](arc42/10-quality-requirements.md)
11. [Risks and Technical Debts](arc42/11-risks-and-technical-debt.md)
12. [Glossary](arc42/12-glossary.md)

## The model

The structure diagrams of sections 3, 5 and 7 are views of one [LikeC4](https://likec4.dev)
model in [`model/`](model/). `mise run views` exports them to Mermaid and writes them between the
`<!-- likec4:<view> -->` markers of the sections; `mise run lint` validates the model and fails when a
section is out of step with it. Other diagrams (sequences, flows, hierarchies) are plain Mermaid
in the sections.

The LikeC4 CLI is a devDependency of [`package.json`](package.json), installed from its lock by
`mise run ci-tools`. To browse the model interactively:

```sh
npm exec --prefix docs/architecture -- likec4 start docs/architecture/model
```

## Maintenance contract

Whenever a spec adds or changes an **actor**, an **external system** or an **integration**
(anything visible in the Landscape or Context views), update the model **in the same change as
the spec**, then run `mise run views`. A spec under `docs/superpowers/specs/` that shifts the
architecture is not complete until the model reflects it.

A **new spec** gets a thin ADR in [`decisions/`](decisions/) (next `NNNN-`, status, date and the
decision, linking to the full spec) in the same change.

The **Hexagon**, **Container** and **Component** views track the *code* rather than the specs:
when knock grows a port and adapter pair, a domain concern or a changed layer boundary, update
them in the same change as the code.

The same rule lives in the repository [`AGENTS.md`](../../AGENTS.md) so every session sees it.
