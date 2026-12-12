# 63. Drop the shared CI socle

Date: 2026-12-12

## Status

Accepted. Supersedes in part [56. Adopt the common CI socle; read the docs on GitHub](0056-adopt-the-common-ci-socle.md)
(the byte-identical CI socle and `socle-drift`; reading the docs on GitHub still stands).

## Context

ADR 0056 made knock adopt the CI socle written in `regis`: the `ci`, `pr-title`, `release`,
`renovate` and `settings` workflows, `.github/renovate.json5`, `.github/apply-settings.sh`,
`.github/pip-audit-gate.py`, `LICENSE`, `SECURITY.md`, `CODE_OF_CONDUCT.md` and a README block,
byte-identical in `regis`, `knock` and `uske`, compared weekly by `socle-drift`.

The three repositories now follow the ontrack-engineering ADRs, which carry the rules the socle
kept in step: commit format, forge and CI, delivery, dependencies, vulnerabilities. Byte-identical
files on top of them are a second mechanism for the same goal, and they block any change that
suits one repository only.

## Decision

- **`socle-drift` is removed, and so is the byte-identity requirement.** knock owns its
  `.github/` files, its `LICENSE`, `SECURITY.md`, `CODE_OF_CONDUCT.md` and README.
- **The rules shared with `regis` and `uske` come from the ontrack-engineering ADRs.**
- **`.github/` is linted like the rest of the repository**: ruff no longer excludes it.

## Consequences

- knock changes its CI without first changing `regis` and copying the change.
- The files may diverge between the three repositories, and nothing reports it; a change wanted
  in all three is made three times, one pull request each.
- The files stay in place with their current content; `extra-*.yml` workflows keep their names.
