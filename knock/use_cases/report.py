"""Structured reconcile result (stdout machine contract).

Tree: run → policies → targets → variants → operations, with `Counts` aggregated
at each level, and the derivations over it (`node_status`, `merge_counts`,
`report_exit_code`). Deletions attach to TargetReport.operations (the domain returns
to_delete at the import/target level, not per variant). Published as JSON Schema.
"""

from __future__ import annotations

from typing import Any, Literal, get_args

from pydantic import BaseModel, computed_field

from knock.domain.admission import RefusalReason
from knock.domain.gate import AppliedOperation, AppliedOperations
from knock.ports.reporter import Counts, ErrorInfo, OperationKind
from knock.ports.tracing import SpanPort

PolicyStatus = Literal["ok", "partial", "failed"]
# VariantReport/TargetReport; kept separate from PolicyStatus to allow future divergence
NodeStatus = Literal["ok", "partial", "failed"]
RunStatus = Literal["ok", "partial", "failed"]
RunMode = Literal["apply", "dry-run"]


class Operation(BaseModel):
    kind: OperationKind
    out_tag: str
    src_tag: str | None = None
    digest: str | None = None  # source/base digest (provenance), NOT the produced image
    applied: bool  # False => planned only (dry-run) or failed
    error: ErrorInfo | None = None  # set => this operation failed
    transform_steps: list[str] | None = None  # applied step names (rebuild); None on a copy
    out_digest: str | None = None  # produced (post-annotate) digest; None unless applied
    pinned_digest: str | None = None  # the pin, set on a pin_mismatch (`digest` = observed)
    # why an approved operation was withheld, or a staged entry refused, anyway: `report-missing`,
    # `report-mismatch`, `report-future-dated` or `conclusion-mismatch` (the report cannot back
    # the admission),
    # `remediation-undeclared` (the plan orders a remediation the import does not declare),
    # `remediation-unstaged` (no `--stage-to`) or `exception-staged` (the exception names the
    # source digest, not the image staging holds)
    reason: str | None = None


class VariantReport(BaseModel):
    name: str
    suffix: str
    status: NodeStatus = "ok"
    totals: Counts
    operations: list[Operation]


class TargetReport(BaseModel):
    dest_repo: str
    status: NodeStatus = "ok"
    variants: list[VariantReport]
    operations: list[Operation]  # target-level ops (deletions)
    totals: Counts


class PolicyReport(BaseModel):
    name: str
    source: str
    status: PolicyStatus
    error: ErrorInfo | None = None
    totals: Counts
    targets: list[TargetReport]


class RunReport(BaseModel):
    mode: RunMode
    status: RunStatus
    totals: Counts
    policies: list[PolicyReport]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def failed_policies(self) -> int:
        """How many policies failed outright.

        `totals` sums *operations*, so a policy that fails before it plans any
        contributes nothing to it — a run reporting `status="failed"` alongside
        `totals.failed == 0` is the normal shape, not a bug. Without this field the
        JSON envelope, which is the documented machine contract, gave a CI consumer
        no way to count those, while the text recap showed it.

        Computed rather than stored so it cannot drift from `policies`.
        """
        return sum(1 for p in self.policies if p.status == "failed")


def node_status(operations: list[Operation]) -> NodeStatus:
    """Classify a node from the operations under it.

    Lives here, not on a planner: it is pure report-shape arithmetic over
    `Operation`, with no coupling to any source class, and every planner needs the
    identical classification.
    """
    if all(op.error is None for op in operations):
        return "ok"
    return "partial" if any(op.error is None for op in operations) else "failed"


_REFUSALS = frozenset(get_args(RefusalReason))


def tool_failure(op: Operation) -> str | None:
    """The error type of an operation where knock, or what it talks to, did not work. None when
    it succeeded, and when it was refused for want of an accepted verdict: that is a decision."""
    return op.error.type if op.error is not None and op.reason not in _REFUSALS else None


def trace_outcome(span: SpanPort, operations: list[Operation]) -> None:
    """End a span on its first operation, the placement; the others, its aliases, can only fail."""
    failure = next((f for op in operations if (f := tool_failure(op)) is not None), None)
    if failure is not None:
        span.fail(failure)
        return
    placed = operations[0]
    span.set_outcome("withheld" if placed.error is not None else placed.kind, placed.reason)


def run_failure(report: RunReport) -> str | None:
    """The first tool failure of a run, as `tool_failure` tells it."""
    for p in report.policies:
        if p.error is not None:
            return p.error.type
        for t in p.targets:
            for op in [*(op for v in t.variants for op in v.operations), *t.operations]:
                if (failure := tool_failure(op)) is not None:
                    return failure
    return None


def merge_counts(parts: list[Counts]) -> Counts:
    """Sum `Counts` field-wise. Pure, source-class agnostic — see `node_status`."""
    return Counts(
        imported=sum(c.imported for c in parts),
        updated=sum(c.updated for c in parts),
        deleted=sum(c.deleted for c in parts),
        aliased=sum(c.aliased for c in parts),
        skipped=sum(c.skipped for c in parts),
        marked=sum(c.marked for c in parts),
        attested=sum(c.attested for c in parts),
        sbom=sum(c.sbom for c in parts),
        withheld=sum(c.withheld for c in parts),
        staged=sum(c.staged for c in parts),
        failed=sum(c.failed for c in parts),
        pin_mismatch=sum(c.pin_mismatch for c in parts),
    )


def counts_of(operations: list[Operation]) -> Counts:
    """Count operations by kind, failures apart. Pure, source-class agnostic — see
    `node_status`: every planner assembles its report from the same arithmetic."""

    def n(kind: str) -> int:
        return sum(1 for op in operations if op.error is None and op.kind == kind)

    return Counts(
        imported=n("imported"),
        updated=n("updated"),
        deleted=n("deleted"),
        aliased=n("aliased"),
        skipped=n("skipped"),
        marked=n("marked"),
        attested=n("attested"),
        sbom=n("sbom"),
        withheld=n("withheld"),
        staged=n("staged"),
        failed=sum(1 for op in operations if op.error is not None),
        pin_mismatch=n("pin_mismatch"),
    )


def report_exit_code(report: RunReport) -> int:
    """0 when nothing failed; otherwise the worst (max) failure exit code,
    across both policy-level errors and per-operation errors."""
    codes: list[int] = []
    for p in report.policies:
        if p.error is not None:
            codes.append(p.error.exit_code)
        for tgt in p.targets:
            for v in tgt.variants:
                codes += [op.error.exit_code for op in v.operations if op.error is not None]
            codes += [op.error.exit_code for op in tgt.operations if op.error is not None]
    return max(codes) if codes else 0


def run_report_json_schema() -> dict[str, Any]:
    """JSON Schema for a RunReport — published for CI consumers to validate output.

    `mode="serialization"`, not the default `"validation"`: consumers validate what
    knock *emits*, and the two schemas differ. A computed field like
    `failed_policies` is absent from the validation schema — it is never an input —
    so the default would publish a contract that omits a key every run actually
    carries, and a strict consumer would reject valid output.
    """
    return RunReport.model_json_schema(mode="serialization")


_PLACING_KINDS = frozenset({"imported", "updated", "staged", "withheld"})


def applied_operations(report: RunReport) -> AppliedOperations:
    """The `--applied-out` document: every placing operation of the run, and why it was
    withheld when it was. Sorted, so the file is stable across runs."""
    ops = [
        AppliedOperation(
            policy=p.name,
            destination=t.dest_repo,
            tag=op.out_tag,
            kind=op.kind,
            source_digest=op.digest or "",
            written_digest=op.out_digest if op.applied else None,
            reason=op.reason,
        )
        for p in report.policies
        for t in p.targets
        for v in t.variants
        for op in v.operations
        if op.kind in _PLACING_KINDS
    ]
    return AppliedOperations(operations=sorted(ops, key=lambda o: (o.policy, o.destination, o.tag)))
