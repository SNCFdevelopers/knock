"""The report an admission rests on, checked before anything is copied.

Admission signs that a digest was judged and accepted (ADR 0072). A `JudgedReport` is a regis report
a verdict can rest on: it judged the expected digest, the verdict can name the one playbook it
applied, and its date is not in the future. An `AcceptedReport` also concludes that the image is
accepted (ADR 0077). `Publisher.admit` takes nothing else, so an image cannot
reach the signature without these checks.

Pure: the caller reads the report and knows which digest it must have judged, the source's under
`reconcile --apply-plan`, the staged image's under `promote`.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

from pydantic import ValidationError

from knock.domain.attestation import (
    SOURCE_DEPENDENCY_NAME,
    TRANSFORM_BUILD_TYPE,
    DependencyPredicate,
    TransformProvenance,
)
from knock.domain.transforms.registry import DEFAULT_REGISTRY
from knock.domain.verdict import (
    PASSED,
    VerdictResult,
    admission_mismatch,
    conclusion_mismatch,
    report_postdated,
)
from knock.errors import DomainError

RefusalReason = Literal[
    "report-missing", "report-mismatch", "report-future-dated", "conclusion-mismatch"
]


class ReportRefusedError(DomainError):
    """A report that cannot back a verdict. `reason` is the code an orchestrator reads."""

    def __init__(self, reason: RefusalReason, message: str) -> None:
        super().__init__(message)
        self.reason: RefusalReason = reason


@dataclass(frozen=True)
class JudgedReport:
    """A regis report a verdict can rest on. Build it with `read`, never directly."""

    content: Mapping[str, Any]

    @staticmethod
    def read(report: Any, digest: str, *, now: datetime) -> JudgedReport:
        """Check that `report` judged `digest` against one playbook, by `now`. Fails closed."""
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
        why = report_postdated(report, now)
        if why is not None:
            raise ReportRefusedError("report-future-dated", why)
        return JudgedReport(content=report)

    def must_conclude(self, result: VerdictResult) -> None:
        """Refuse to let the report back a verdict it does not conclude. Fails closed."""
        why = conclusion_mismatch(self.content, result)
        if why is not None:
            raise ReportRefusedError("conclusion-mismatch", why)


@dataclass(frozen=True)
class AcceptedReport(JudgedReport):
    """A report that can back an admission. Build it with `accept`, never directly."""

    @staticmethod
    def accept(report: Any, digest: str, *, now: datetime) -> AcceptedReport:
        """`JudgedReport.read`, and the report concludes that the image is accepted."""
        judged = JudgedReport.read(report, digest, now=now)
        judged.must_conclude(PASSED)
        return AcceptedReport(content=judged.content)


def _adds_only(provenance: TransformProvenance) -> bool:
    """Whether a rebuild only added to its source. An unknown step is not known to."""
    asked = provenance.build_definition.external_parameters
    known = set(DEFAULT_REGISTRY.names())
    return asked.remediation is None and all(
        step.name in known and not DEFAULT_REGISTRY.get(step.name).alters_behavior
        for step in asked.steps
    )


def inherited_sources(*, copies: Iterable[Any], rebuilds: Iterable[Any]) -> frozenset[str]:
    """The source digests whose verdict a placed image inherits (ADR 0072).

    `copies` and `rebuilds` are the image's verified lineage predicates (`dependency/v1` and SLSA
    Provenance). A copy inherits, and so does a rebuild that only adds. A remediated rebuild, or
    one whose transform alters behavior, does not. A predicate knock did not write says nothing.
    """
    digests: list[dict[str, str]] = []
    for predicate in copies:
        try:
            digests.append(DependencyPredicate.model_validate(predicate).upstream.digest)
        except ValidationError:
            continue
    for predicate in rebuilds:
        try:
            provenance = TransformProvenance.model_validate(predicate)
        except ValidationError:
            continue
        definition = provenance.build_definition
        if definition.build_type == TRANSFORM_BUILD_TYPE and _adds_only(provenance):
            digests += [
                d.digest
                for d in definition.resolved_dependencies
                if d.name == SOURCE_DEPENDENCY_NAME
            ]
    return frozenset(f"{algo}:{value}" for d in digests for algo, value in d.items())
