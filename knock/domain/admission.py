"""The report an admission rests on, checked before anything is copied.

Admission signs that a digest was judged (ADR 0072). A `JudgedReport` is a regis report that can
back that: it judged the expected digest, and a verdict can name the one playbook it applied.
`Publisher.admit` takes nothing else, so an image cannot reach the signature without this check.

Pure: the caller reads the report and knows which digest it must have judged, the source's under
`reconcile --apply-plan`, the staged image's under `promote`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from knock.domain.verdict import admission_mismatch
from knock.errors import DomainError

RefusalReason = Literal["report-missing", "report-mismatch"]


class ReportRefusedError(DomainError):
    """A report that cannot back an admission. `reason` is the code an orchestrator reads."""

    def __init__(self, reason: RefusalReason, message: str) -> None:
        super().__init__(message)
        self.reason: RefusalReason = reason


@dataclass(frozen=True)
class JudgedReport:
    """A regis report that can back an admission. Build it with `accept`, never directly."""

    content: Mapping[str, Any]

    @classmethod
    def accept(cls, report: Any, digest: str) -> JudgedReport:
        """Check that `report` judged `digest` against one playbook. Fails closed."""
        if report is None:
            raise ReportRefusedError("report-missing", f"no report was handed for {digest}")
        why = admission_mismatch(report, digest)
        if why is not None:
            raise ReportRefusedError("report-mismatch", why)
        playbooks = report["playbooks"]  # a list of one or more: `admission_mismatch` read it
        if len(playbooks) > 1:
            # The VSA names one policy: signing it would hide what the other playbooks said.
            raise ReportRefusedError(
                "report-mismatch",
                f"the report was judged on {len(playbooks)} playbooks, a verdict names only one",
            )
        return cls(content=report)
