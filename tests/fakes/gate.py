from __future__ import annotations

from collections.abc import Callable
from typing import Any

from knock.domain.gate import Gate, ReconcilePlan


def judged_report(digest: str) -> dict[str, Any]:
    """A regis report that accepted `digest` (only what knock reads)."""
    return {
        "request": {"digest": digest},
        "playbooks": [{"ruleset_hash": "sha256:" + "f" * 64, "conclusion": "accepted"}],
    }


def approve_all(plan_out: Callable[[Gate], object]) -> Gate:
    """The gate of an orchestrator that accepts every operation `plan_out` records."""
    recording = Gate()
    plan_out(recording)
    return Gate.from_plan(
        ReconcilePlan(operations=recording.planned),
        {op.key(): judged_report(op.source_digest) for op in recording.planned},
    )
