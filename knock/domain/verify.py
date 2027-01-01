"""Pure decision logic for `knock verify` — the read-side gate over knock's referrers.

No I/O, no config, no clock of its own: the use case resolves facts (annotations,
referrers, verified VSAs) and the clock, and passes them in. Two requirements read SLSA
VSAs (#389), each its own kind: `verdict` the ones that rest on a regis report,
`scan-threshold` the ones `knock attach --fail-on` signs. The newest of the kind must say
`PASSED`, and be younger than `--max-age` (a VSA has no expiry field: its reader decides).
"""

from __future__ import annotations

import enum
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from knock.domain.verdict import PASSED, ReadVerdict
from knock.errors import ConfigError


class Requirement(enum.StrEnum):
    stamp = "stamp"
    verdict = "verdict"
    scan_threshold = "scan-threshold"
    sbom = "sbom"
    image_signature = "image-signature"


_DURATION_RE = re.compile(r"^(\d+)([dhms])$")
_UNIT = {"d": "days", "h": "hours", "m": "minutes", "s": "seconds"}


def parse_duration(text: str) -> timedelta:
    """`"7d" | "12h" | "30m" | "45s"` -> timedelta. Anything else -> ConfigError."""
    m = _DURATION_RE.match(text)
    if not m:
        raise ConfigError(f"invalid --max-age {text!r}; use forms like 7d, 12h, 30m, 45s")
    return timedelta(**{_UNIT[m.group(2)]: int(m.group(1))})


def parse_requirements(text: str) -> set[Requirement]:
    """Comma-separated subset of the Requirement values. Unknown token -> ConfigError."""
    out: set[Requirement] = set()
    for token in (t.strip() for t in text.split(",") if t.strip()):
        try:
            out.add(Requirement(token))
        except ValueError:
            allowed = ", ".join(r.value for r in Requirement)
            raise ConfigError(f"unknown --require {token!r}; allowed: {allowed}") from None
    if not out:
        allowed = ", ".join(r.value for r in Requirement)
        raise ConfigError("--require must name at least one of: " + allowed)
    return out


@dataclass(frozen=True)
class RequirementOutcome:
    requirement: Requirement
    passed: bool
    detail: str


@dataclass(frozen=True)
class VerifyReport:
    outcomes: tuple[RequirementOutcome, ...]

    @property
    def passed(self) -> bool:
        return all(o.passed for o in self.outcomes)


def _stamp_outcome(present: bool) -> RequirementOutcome:
    return RequirementOutcome(
        Requirement.stamp,
        present,
        "knock stamp present" if present else "no knock stamp on the manifest",
    )


def _sbom_outcome(present: bool) -> RequirementOutcome:
    return RequirementOutcome(
        Requirement.sbom,
        present,
        "SBOM referrer present" if present else "no SBOM referrer",
    )


def _signature_outcome(signed: bool) -> RequirementOutcome:
    return RequirementOutcome(
        Requirement.image_signature,
        signed,
        "verified image signature (admitted)" if signed else "no verifiable image signature",
    )


def _vsa_outcome(
    requirement: Requirement, verdicts: list[ReadVerdict], max_age: timedelta, now: datetime
) -> RequirementOutcome:
    """The newest VSA of one kind; `verdicts` holds no other."""
    label = requirement.value
    if not verdicts:
        return RequirementOutcome(requirement, False, f"no verifiable {label} (VSA)")
    # A re-judgment writes a new VSA and keeps the old one: the newest is the verdict.
    newest = max(verdicts, key=lambda v: v.time_verified)
    age = now - newest.time_verified
    if newest.verification_result != PASSED:
        return RequirementOutcome(requirement, False, f"{label} {newest.verification_result}")
    if age > max_age:
        return RequirementOutcome(
            requirement,
            False,
            f"{label} reached {int(age.total_seconds())}s ago > "
            f"{int(max_age.total_seconds())}s allowed",
        )
    levels = f" ({', '.join(newest.verified_levels)})" if newest.verified_levels else ""
    return RequirementOutcome(
        requirement,
        True,
        f"{label} PASSED{levels}, reached {int(age.total_seconds())}s ago",
    )


def evaluate(
    *,
    requirements: set[Requirement],
    stamp_present: bool,
    sbom_present: bool,
    verdicts: list[ReadVerdict],
    max_age: timedelta,
    now: datetime,
    image_signed: bool = False,
) -> VerifyReport:
    outcomes: list[RequirementOutcome] = []
    if Requirement.stamp in requirements:
        outcomes.append(_stamp_outcome(stamp_present))
    if Requirement.verdict in requirements:
        judged = [v for v in verdicts if v.rests_on_regis]
        outcomes.append(_vsa_outcome(Requirement.verdict, judged, max_age, now))
    if Requirement.scan_threshold in requirements:
        scans = [v for v in verdicts if v.is_scan_threshold]
        outcomes.append(_vsa_outcome(Requirement.scan_threshold, scans, max_age, now))
    if Requirement.sbom in requirements:
        outcomes.append(_sbom_outcome(sbom_present))
    if Requirement.image_signature in requirements:
        outcomes.append(_signature_outcome(image_signed))
    return VerifyReport(outcomes=tuple(outcomes))
