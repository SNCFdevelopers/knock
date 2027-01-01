"""The gate between reconcile's diff and its application (D-30, form b).

knock does not call an evaluator. `reconcile --plan-out` writes a `ReconcilePlan` — every
import, update and rebuild the run would perform — and `reconcile --apply-plan` applies only
the operations a filtered copy of that plan still names. The orchestrator evaluates the source
digests in between and removes the refused entries: absence is refusal.

An approval is bound to the source DIGEST, never the tag: if upstream re-pushed the tag after
the plan was written, the live operation no longer matches and is withheld (fails closed).

The same seam is played a second time for rebuilt images. With a staging registry,
`reconcile --apply-plan` pushes what it BUILDS there instead of to the destination and writes
a `StagedRebuilds` document; the orchestrator evaluates the staged digests and removes the
refused entries; `promote` places the rest. A REMEDIATED image is staged, and so is a rebuild
whose transform ALTERS BEHAVIOR (`setUser`, `removePackages`): a copy is byte-identical to the
source the first seam judged, and a transform-only rebuild that only hardens is a placement
invariant nobody judges again.

A plan operation may carry a remediation order (`remediate: {epoch}`), added by the
orchestrator: knock then applies the import's `remediate:` steps to that operation only. The
order is outside the key, like `transformed`: knock learns WHAT to repair, never who decided.

A plan operation may instead carry an exception (`exception: {by, why, at}`): a person places the
image despite its verdict. It stands in for the report, and the image is placed, not admitted.
It holds for the source digest only, so an image held in staging is withheld.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Literal, Self

from pydantic import AliasChoices, ConfigDict, Field, model_validator

from knock.domain.expand import ExpandedImport
from knock.domain.mirror_policy import _CamelModel
from knock.domain.placement_exception import PlacementException
from knock.domain.transforms.registry import DEFAULT_REGISTRY
from knock.domain.transforms.steps import EPOCH_PATTERN

PlanKind = Literal["import", "update", "rebuild"]
GateKey = tuple[str, str, str, str, str]


class RemediationOrder(_CamelModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    # Interpolated into a RUN instruction: refused at load when outside this alphabet.
    epoch: str = Field(pattern=EPOCH_PATTERN)


class Evidence(_CamelModel):
    """What the orchestrator judged an operation on, handed to knock to attest (#376)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    report: str = Field(
        description=(
            "Path of the regis report (JSON) the verdict was reached on, relative to this "
            "document. knock checks that it judged the approved digest, and signs it on the "
            "placed digest as https://regis.dev/predicate/report/v1."
        )
    )


class PlannedOperation(_CamelModel):
    model_config = ConfigDict(frozen=True)

    policy: str
    kind: PlanKind
    destination: str  # destination repository, e.g. harbor.corp/hub/redis
    tag: str  # destination tag (variant suffix included)
    source: str  # source repository, e.g. docker.io/library/redis
    source_tag: str
    source_digest: str  # what the evaluator judges: {source}@{sourceDigest}
    # Whether applying this operation BUILDS an image (the policy resolves a transform onto it)
    # or copies the source. Informative: not part of the key, so an approval stays bound to the
    # digest and a plan filtered by a tool that drops the field still applies.
    transformed: bool = False
    # Written by the orchestrator, never by `--plan-out`: apply this import's `remediate:`
    # steps to this operation, with this epoch. Outside the key, like `transformed`.
    remediate: RemediationOrder | None = None
    evidence: Evidence | None = Field(
        default=None,
        description=(
            "Written by the orchestrator on an approved operation: what it was judged on. Not "
            "part of the key. Required when the policy admits: without it, or when the report "
            "judged another digest, the operation is withheld."
        ),
    )
    exception: PlacementException | None = Field(
        default=None,
        description=(
            "Written by the orchestrator: a person places this image despite its verdict. Not "
            "part of the key. knock places and stamps the image without admitting it, even when "
            "the policy admits, and signs the exception on the placed digest. Exclusive with "
            "`evidence` and `remediate`. An image that staging would hold is withheld "
            "(`exception-staged`): the exception names the source digest, not the built one."
        ),
    )
    # Informative: the destination tag this operation replaces carries a remediation, so an
    # orchestrator can renew the order instead of letting a rebuild undo the repair.
    remediated: bool = False
    # Informative: applying this operation holds its image in staging for a verdict (its
    # transform alters behavior), so an orchestrator provides staging or withholds it.
    staged: bool = False
    # The transform version knock annotates on the image it builds; absent on a copy.
    transform_version: str | None = None

    @model_validator(mode="after")
    def _one_ground(self) -> Self:
        if self.exception is not None and (self.evidence or self.remediate):
            raise ValueError(
                "`exception` excludes `evidence` and `remediate`: an operation is judged, "
                "repaired, or placed by exception"
            )
        return self

    def key(self) -> GateKey:
        return (self.policy, self.destination, self.tag, self.kind, self.source_digest)


class ReconcilePlan(_CamelModel):
    api_version: Literal["knock.io/v1alpha1"] = "knock.io/v1alpha1"
    kind: Literal["ReconcilePlan"] = "ReconcilePlan"
    operations: list[PlannedOperation] = Field(default_factory=list)


def reconcile_plan_json_schema() -> dict[str, Any]:
    return ReconcilePlan.model_json_schema(by_alias=True)


@dataclass
class Gate:
    """`approved is None` records every planned operation and admits it (`--plan-out`, a dry
    run). Otherwise it admits exactly the approved keys and records nothing (`--apply-plan`)."""

    approved: frozenset[GateKey] | None = None
    planned: list[PlannedOperation] = field(default_factory=list)
    orders: dict[GateKey, RemediationOrder] = field(default_factory=dict)
    # the reports the orchestrator handed for each approved key, already read (the caller
    # reads the files: the domain does no I/O)
    reports: dict[GateKey, Any] = field(default_factory=dict)
    exceptions: dict[GateKey, PlacementException] = field(default_factory=dict)
    # the approved plan's operations, as read (`--apply-plan`); empty for a recording gate
    operations: tuple[PlannedOperation, ...] = ()

    @classmethod
    def from_plan(cls, plan: ReconcilePlan, reports: dict[GateKey, Any] | None = None) -> Gate:
        return cls(
            approved=frozenset(op.key() for op in plan.operations),
            orders={op.key(): op.remediate for op in plan.operations if op.remediate},
            reports=dict(reports or {}),
            exceptions={op.key(): op.exception for op in plan.operations if op.exception},
            operations=tuple(plan.operations),
        )

    def report(self, op: PlannedOperation) -> Any:
        """The report the approved plan hands for `op`, or None."""
        return self.reports.get(op.key())

    def exception(self, op: PlannedOperation) -> PlacementException | None:
        """The exception the approved plan marks `op` with, if any."""
        return self.exceptions.get(op.key())

    def order(self, op: PlannedOperation) -> RemediationOrder | None:
        """The remediation the approved plan orders for `op`, if any."""
        return self.orders.get(op.key())

    def admits(self, op: PlannedOperation) -> bool:
        if self.approved is None:
            self.planned.append(op)
            return True
        return op.key() in self.approved


class StagedEntry(_CamelModel):
    """One rebuilt image held in the staging registry, and where it is meant to go."""

    model_config = ConfigDict(frozen=True)

    policy: str
    # `import` is a Python keyword: the field is `import_name`, the document key `import`.
    import_name: str = Field(
        validation_alias=AliasChoices("import", "import_name"), serialization_alias="import"
    )
    variant: str
    kind: PlanKind
    destination: str  # destination repository, e.g. harbor.corp/hub/redis
    tag: str  # destination tag (variant suffix included)
    source: str
    source_tag: str
    source_digest: str
    staged: str  # staged repository: the destination, re-rooted under the staging registry
    staged_digest: str  # what the evaluator judges: {staged}@{stagedDigest}
    # Aliases reconcile resolved onto this tag. Recorded here so promote replays reconcile's
    # rule instead of computing a second one from whatever the destination holds.
    aliases: tuple[str, ...] = ()
    # The epoch of the remediation order this image was built under.
    epoch: str | None = None
    # The transform version annotated on the staged image.
    transform_version: str | None = None
    evidence: Evidence | None = Field(
        default=None,
        description=(
            "Written by the orchestrator once it judged the staged digest: what it was judged "
            "on. Required to promote an image whose policy admits."
        ),
    )


class StagedRebuilds(_CamelModel):
    api_version: Literal["knock.io/v1alpha1"] = "knock.io/v1alpha1"
    kind: Literal["StagedRebuilds"] = "StagedRebuilds"
    entries: list[StagedEntry] = Field(default_factory=list)


class AppliedOperation(_CamelModel):
    """One operation `--apply-plan` applied, held in staging, or withheld."""

    model_config = ConfigDict(frozen=True)

    policy: str
    destination: str  # destination repository, e.g. harbor.corp/hub/redis
    tag: str
    kind: str  # the run report's operation kind: imported / updated / staged / withheld
    source_digest: str
    # what knock wrote, at the destination or in staging; absent when withheld or failed
    written_digest: str | None = None
    # why an approved operation was withheld anyway (`conclusion-mismatch`,
    # `remediation-undeclared`, `exception-staged`, ...)
    reason: str | None = None


class AppliedOperations(_CamelModel):
    """What `--apply-plan` did with each operation: the source → written digest link an
    orchestrator journals, and the reasons it withheld what it could not honour."""

    api_version: Literal["knock.io/v1alpha1"] = "knock.io/v1alpha1"
    kind: Literal["AppliedOperations"] = "AppliedOperations"
    operations: list[AppliedOperation] = Field(default_factory=list)


def applied_operations_json_schema() -> dict[str, Any]:
    return AppliedOperations.model_json_schema(by_alias=True)


def staged_rebuilds_json_schema() -> dict[str, Any]:
    return StagedRebuilds.model_json_schema(by_alias=True)


def staged_repository(destination: str, *, destination_host: str, staging_host: str) -> str:
    """`destination`, re-rooted under the staging registry: same path, other host.

    Keeping the path means two destinations of one policy never collide in staging, and
    that promote can re-derive the staged location instead of trusting a file for it.
    """
    prefix = destination_host + "/"
    if not destination.startswith(prefix):
        raise ValueError(f"{destination!r} is not under {destination_host!r}")
    return f"{staging_host}/{destination[len(prefix) :]}"


def stages(*, remediated: bool, alters_behavior: bool = False) -> bool:
    """Whether an operation is held in staging: one the plan orders remediated, or one whose
    transform alters behavior. A hardening-only rebuild and a copy are placed directly."""
    return remediated or alters_behavior


def behavior_altering_builds(
    operations: Iterable[PlannedOperation],
    imports: Iterable[tuple[str, str, ExpandedImport]],
) -> list[tuple[str, str]]:
    """The (import, step) pairs of a plan's build operations whose transform alters behavior.

    `imports` pairs each (policy, destination repository) with its expanded import. An
    import with a transform builds every operation of its destination, so any approved
    operation on that (policy, destination) is a build of it; every variant's list is read.
    Sorted and unique: the apply entry names them in one refusal.
    """
    altering: dict[tuple[str, str], set[tuple[str, str]]] = {}
    for policy, destination, imp in imports:
        pairs = {
            (imp.name, step.name)
            for v in imp.variants
            for step in v.transform
            if DEFAULT_REGISTRY.get(step.name).alters_behavior
        }
        if pairs:
            altering[(policy, destination)] = pairs
    found: set[tuple[str, str]] = set()
    for op in operations:
        found |= altering.get((op.policy, op.destination), set())
    return sorted(found)
