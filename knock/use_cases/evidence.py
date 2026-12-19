"""Read the reports an orchestrator hands knock as evidence (#376).

A plan entry or a staged entry names its report as a path, relative to the document
that names it. Reading it is file I/O, so it happens here, before the domain sees it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from knock.domain.gate import GateKey, ReconcilePlan
from knock.errors import ConfigError


def read_report(path: str, *, base: Path) -> Any:
    """The JSON report at `path`, relative to `base` unless absolute. ConfigError if unreadable."""
    target = Path(path)
    if not target.is_absolute():
        target = base / target
    try:
        return json.loads(target.read_text())
    except (OSError, ValueError) as exc:
        raise ConfigError(f"evidence report {path}: {exc}") from exc


def plan_reports(plan: ReconcilePlan, *, base: Path) -> dict[GateKey, Any]:
    """Every report an approved plan hands, by the key of its operation."""
    return {
        op.key(): read_report(op.evidence.report, base=base)
        for op in plan.operations
        if op.evidence is not None
    }
