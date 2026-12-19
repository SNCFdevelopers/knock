"""The regis report an admission was judged on, attested on the admitted digest (#376).

When a new playbook is published, every placed image is re-judged with
`regis evaluate <report>`, without a new scan. That needs the report the admission
verdict was reached on: a new scan would judge other findings (the vulnerability
database moves daily, tools change, the upstream may be gone). The orchestrator hands
that report to knock in the approved plan (`evidence.report`); knock checks that it
judged the approved digest, and signs it as an in-toto statement on the placed digest.

The predicate is the regis report as regis wrote it: regis owns its schema, knock only
wraps it. Pure: no file I/O, the caller reads the file.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from knock.domain.attestation import STATEMENT_TYPE, in_toto_digest

# regis owns the type, as it owns `declarations/v1`. The predicate is a regis report
# (its published `report.schema.json`).
REPORT_PREDICATE_TYPE = "https://regis.dev/predicate/report/v1"


def analyzed_digest(report: Mapping[str, Any]) -> str | None:
    """The digest a regis report judged: `request.digest`, else a digest `request.tag`.

    regis may spell it `sha256-…` (the form of a tag); it is read back as `sha256:…`.
    """
    request = report.get("request")
    if not isinstance(request, Mapping):
        return None
    for key in ("digest", "tag"):
        value = request.get(key)
        if isinstance(value, str) and value.startswith("sha256-"):
            value = "sha256:" + value.removeprefix("sha256-")
        if isinstance(value, str) and value.startswith("sha256:") and len(value) > 7:
            return value
    return None


def report_mismatch(report: Any, expected_digest: str) -> str | None:
    """Why `report` cannot be attested for `expected_digest`, or None when it can.

    Fails closed: a report that is not an object, says nothing of its digest, or judged
    another digest is refused.
    """
    if not isinstance(report, Mapping):
        return "the report is not a JSON object"
    judged = analyzed_digest(report)
    if judged is None:
        return "the report does not say which digest it judged (request.digest)"
    if judged != expected_digest:
        return f"the report judged {judged}, not {expected_digest}"
    return None


def build_report_statement(
    *, subject_name: str, subject_digest: str, report: Mapping[str, Any]
) -> dict[str, Any]:
    """The in-toto Statement whose predicate is the regis report, on the placed digest."""
    return {
        "_type": STATEMENT_TYPE,
        "subject": [{"name": subject_name, "digest": in_toto_digest(subject_digest)}],
        "predicateType": REPORT_PREDICATE_TYPE,
        "predicate": dict(report),
    }
