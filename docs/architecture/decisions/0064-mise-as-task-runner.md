# 64. mise tasks as the task runner

Date: 2026-12-12

## Status

Proposed

## Context

The CI, the contributors and the kind demo ran knock's commands through a `Makefile`: the CI
targets (`ci-tools`, `lint`, `test`, `security`, `image`, `smoke`, `settings`), `reference` and
`views`, and about twenty targets that drive the reference deployment on kind (`demo`, `local`,
`demo-mongobleed`, `blast-radius`, `dt-ui`, ...). `mise.toml` already pins `lychee`, and `regis` and
`uske` moved their commands to mise tasks, so two tools described one workflow.

## Decision

- **Every `Makefile` target becomes a task in `mise.toml`, under the same name**, and the
  `Makefile` is deleted. `mise tasks` lists them; `help` is gone.
- **The CI calls only `mise run <task>`.** It installs mise with `jdx/mise-action`, without
  installing tools: no task calls a mise tool, and `mise.toml` has no lockfile yet.
- **The make variables become `[vars]` that read the environment first**: `CLUSTER`, `IMAGE`, `NS`,
  `OVERLAY`, `ARGOCD_REPO_URL`, `ARGOCD_REPO_REF`, `ARGOCD_VERSION`, `LOCAL_REG` and `CI_IMAGE`
  keep their defaults and are overridden the same way: `CLUSTER=mine mise run demo`. They are
  not exported to the shell that `mise activate` sets up.

## Consequences

- One tool pins the binaries and runs the commands, locally and in CI.
- Recipes are plain shell run with `errexit`, without make's `$$` escaping and `$(MAKE)`
  recursion. A recipe line that make ran with `-` (ignore errors) ends in `|| true`.
  Prerequisites that make ran in order (`demo`: `cluster`, `kind-image`, `argocd`) are
  called in order at the top of the task, since mise runs `depends` in parallel.
- `make demo` becomes `mise run demo` in the docs and in the comments of `deploy/`; the specs in
  `docs/superpowers/`, `openspec/` and earlier ADRs keep `make` as written.
