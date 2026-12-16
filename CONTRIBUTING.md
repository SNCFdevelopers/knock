# Contributing

Contributions are welcome. By submitting one, you agree that it is licensed under the
Apache License 2.0, as section 5 of the [LICENSE](LICENSE) states. No CLA or sign-off is required.

## Before you open a pull request

- Run `mise run check` locally: lint, test, security, then `ontrack check`. The CI runs the same tasks.
- Title the pull request with [Conventional Commits](https://www.conventionalcommits.org/)
  (`feat: …`, `fix(cli): …`). The title becomes the squashed commit, and it drives the
  version and the changelog.
- Report vulnerabilities privately: see [SECURITY.md](SECURITY.md).

Conventions and architecture notes for this repository are in [AGENTS.md](AGENTS.md).

## Development

```bash
mise run setup                                   # pinned tools, Python and Node deps
mise run check                                   # what to run before pushing
mise run lint                                    # ruff, mypy strict, docs/reference up to date
mise run test                                    # full suite with the coverage gate
mise run security                                # pip-audit, blocking from HIGH
mise run build                                   # build the runtime image and smoke-test it
uv run python -m pytest --no-cov <path>          # a single test file or test, no coverage gate
```

The CI runs the same mise tasks. Coverage gate: **≥ 90 % global branch coverage**.
