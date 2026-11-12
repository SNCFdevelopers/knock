# 60. `setUser` on a remediation order, for a root source only

Date: 2026-11-12

## Status

Accepted.

Builds on [54. `upgradePackages`, the repair step](0054-upgrade-packages-step.md) (a remediation
applies on the plan's order only) and [59. Hardening steps, and a probe for the ones that change
behavior](0059-hardening-steps.md) (`setUser`, its probe, its place at the end of the steps).

## Context

The orchestrator that judges a source orders a remediation when every critical rule the source
fails is one a repair fixes. Since regis 0.43.1, the rule that refuses an image running as root
fails every image that declares no user, which is most base images. That refusal was not
repairable: `setUser` existed under `transform:` only, applied to every rebuild of an import, and
a source refused for running as root never got an order. The repair path for fixable CVEs was
blocked for those images too, since the order needs every failed critical rule to be repairable.

## Decision

- **`remediate:` accepts `setUser`.** Same rules as under `transform:`: once, last of the build's
  steps (transform, then remediation), and the import declares a `probe`. A transform that ends
  with `setUser` still leaves no room for a remediation step after it.
- **The probe is required at validation.** A `setUser` under `remediate:` (import, defaults or
  variant) without a probe is refused when the policy is parsed, not when the first order comes.
- **Root sources only.** Under an order, `setUser` applies when the source runs as root: no
  `User`, or `root`, `0`, `0:0`, `root:root`. A source that declares another user keeps it: the
  step is left out of the build before rendering, the stamp carries
  `io.knock.remediation.skipped: setUser:source-not-root`, and the signed predicate lists it under
  `remediation.skipped` (`name`, `reason`, `source_user`), outside `remediation.steps`. An
  upstream's choice of user is never replaced on a repair the user did not need.
- **Decided before rendering.** The use case knows the source user when it assembles an ordered
  operation's steps; `render()` is unchanged, and restores the source user as it always did.

## Consequences

- An orchestrator can tag the root rule as repairable, and a policy that declares `setUser` under
  `remediate:` gets a source refused for root (and fixable OS-package CVEs) repaired in one build,
  judged again in staging.
- A policy that does not declare it gets the order all the same: the repaired image still runs as
  root, is refused again, and the orchestrator closes the source after its one attempt.
- `setUser` does not `chown` (ADR 59). An image that needs root to start fails its probe and is
  not staged.
- The predicate gains an optional field; an older remediation predicate is unchanged.

Alternatives not taken: an `onlyIfRoot` parameter on `setUser` (a policy could forget it, and it
means nothing under `transform:`); deciding inside the step's fragment (a fragment sees its own
parameters, not the source image).
