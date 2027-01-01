"""The admission verdict as a SLSA Verification Summary Attestation (VSA v1, #389).

A VSA says "this verifier checked this artifact against this policy, at this time, with
this result". It is the one verdict a reader (Kyverno at the cluster, a deployment tool,
`knock verify --require verdict`) has to know: no knock schema.

Three writers in knock:

- admission (`reconcile --apply-plan`, `promote`): the orchestrator approved the digest
  on a regis report (`evidence.report`, #376); knock writes a `PASSED` VSA whose policy is
  the playbook the report names, and whose input is the attested report;
- `knock sign-verdicts`: the orchestrator judged a placed digest again, on a report it kept or
  on a new one. The VSA says `PASSED` or `FAILED`, and its input is the attested report (#420);
- `knock attach --fail-on`: the severity threshold is the policy, the attached scan
  report is the input, the result is `PASSED` or `FAILED`. It is no verdict: nobody but
  regis judges (ADR 0072). A reader tells the two apart with `ReadVerdict`.

No expiry field: a reader refuses a VSA whose `timeVerified` is older than it tolerates
(decided on #389).

A re-judgment writes a new VSA next to the old ones, and the last one signed is the verdict.
`timeVerified` cannot say which: it is the age of the findings, and a playbook replayed on the
same report does not change them. `timestamp` does (ADR 0071).

Pure: no I/O, no clock. The caller passes the time and the facts.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from knock.domain.admission_report import REPORT_PREDICATE_TYPE, report_mismatch
from knock.domain.attestation import STATEMENT_TYPE, in_toto_digest, source_uri

VSA_PREDICATE_TYPE = "https://slsa.dev/verification_summary/v1"

# How far ahead of a reader's clock a date may be. Clocks disagree by seconds; further ahead, the
# date is wrong, or written to win over every later verdict (ADR 0075).
CLOCK_TOLERANCE: Final = timedelta(minutes=5)

# The policy of `knock attach --fail-on <severity>`: no finding at or above it.
FAIL_ON_POLICY_URI = "https://knock.dev/policies/fail-on/v1"

# Custom `verifiedLevels` values must not start with `SLSA_` (VSA v1).
TIER_LEVEL_PREFIX = "REGIS_TIER_"

PASSED: Final = "PASSED"
FAILED: Final = "FAILED"
VerdictResult = Literal["PASSED", "FAILED"]

# The regis `conclusion` each result states. `inconclusive`, or no conclusion, backs neither.
_CONCLUSION: Final[Mapping[VerdictResult, str]] = {PASSED: "accepted", FAILED: "refused"}


class VerdictDescriptor(BaseModel):
    """An in-toto ResourceDescriptor: at least one of `uri` and `digest`."""

    model_config = ConfigDict(extra="forbid")

    uri: str | None = None
    digest: dict[str, str] | None = None
    name: str | None = None

    @model_validator(mode="after")
    def _names_something(self) -> VerdictDescriptor:
        if not self.uri and not self.digest:
            raise ValueError("a resource descriptor needs a uri or a digest")
        return self


class Verifier(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Who verified: the admission identity (KNOCK_ATTEST_BUILDER_ID).")
    version: dict[str, str] = Field(
        default_factory=dict,
        description="Tool -> version of what the verdict rests on (regis and its analyzers).",
    )


class VerificationSummary(BaseModel):
    """SLSA VSA v1, as knock writes it."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    verifier: Verifier
    time_verified: str = Field(
        alias="timeVerified",
        description=(
            "When the artifact was analyzed: the age of the findings, which judging them again "
            "does not change. The verdict has no expiry field: a reader refuses one older than "
            "it tolerates (knock verify --max-age)."
        ),
    )
    timestamp: str = Field(
        description=(
            "When knock signed this verdict. Not a SLSA field: it orders the verdicts of one "
            "digest, and the last one signed wins. Kyverno reads it by this name."
        ),
    )
    resource_uri: str = Field(alias="resourceUri")
    policy: VerdictDescriptor
    input_attestations: list[VerdictDescriptor] = Field(
        default_factory=list, alias="inputAttestations"
    )
    verification_result: VerdictResult = Field(alias="verificationResult")
    verified_levels: list[str] = Field(default_factory=list, alias="verifiedLevels")


class ReadDescriptor(BaseModel):
    model_config = ConfigDict(extra="ignore")

    uri: str = ""
    name: str = ""
    digest: dict[str, str] = Field(default_factory=dict)


class ReadVerdict(BaseModel):
    """The fields a reader needs from any VSA, whoever wrote it: unknown fields ignored."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    policy: ReadDescriptor = ReadDescriptor()
    input_attestations: list[ReadDescriptor] = Field(default=[], alias="inputAttestations")

    time_verified: datetime = Field(alias="timeVerified")
    signed_at: datetime | None = Field(default=None, alias="timestamp")
    verification_result: VerdictResult = Field(alias="verificationResult")
    resource_uri: str = Field(default="", alias="resourceUri")
    verified_levels: list[str] = Field(default_factory=list, alias="verifiedLevels")

    @property
    def order(self) -> tuple[datetime, bool]:
        """What ranks two verdicts of one digest: the last one signed wins, a refusal on a tie.

        A VSA that does not say when it was signed ranks by its `timeVerified`.
        """
        return self.signed_at or self.time_verified, self.verification_result == FAILED

    def postdated(self, now: datetime) -> str | None:
        """Which of its dates is in the future of `now`, clocks tolerated, or None."""
        for name, moment in (("timestamp", self.signed_at), ("timeVerified", self.time_verified)):
            if moment is not None and moment - now > CLOCK_TOLERANCE:
                return f"{name} {moment.isoformat()}"
        return None

    @property
    def repository(self) -> str:
        """The repository `resourceUri` names (see `resource_uri`), "" when it names none."""
        scheme, _, rest = self.resource_uri.partition("://")
        repository, _, digest = rest.partition("@")
        return repository if scheme == "oci" and digest else ""

    @property
    def rests_on_regis(self) -> bool:
        """A regis verdict: the VSA names the regis report it was reached on.

        A scan threshold never is one: `attach` names its input after the SARIF tool, which
        whoever wrote the SARIF chose.
        """
        return not self.is_scan_threshold and any(
            i.name == REPORT_PREDICATE_TYPE for i in self.input_attestations
        )

    @property
    def is_scan_threshold(self) -> bool:
        """The result of `knock attach --fail-on`: a scan compared with a severity."""
        return self.policy.uri.partition("#")[0] == FAIL_ON_POLICY_URI


def latest_verdict(verdicts: Iterable[ReadVerdict]) -> ReadVerdict | None:
    """The verdict that holds: the last one signed (`ReadVerdict.order`)."""
    return max(verdicts, key=lambda v: v.order, default=None)


def resource_uri(repository: str, digest: str) -> str:
    """`harbor.example/team/app`, `sha256:…` -> `oci://harbor.example/team/app@sha256:…`."""
    return f"{source_uri(repository)}@{digest}"


def tier_level(tier: str) -> str:
    """`Gold` -> `REGIS_TIER_GOLD`; anything but letters and digits becomes `_`."""
    return TIER_LEVEL_PREFIX + re.sub(r"[^A-Z0-9]+", "_", tier.upper()).strip("_")


def _as_signed(value: Any) -> Any:
    """`value` with its numbers as they come back from a signed predicate.

    cosign reads every number as a double and writes `7.0` as `7`: without this, the digest of a
    report would not be the one of its own attestation.
    """
    if isinstance(value, Mapping):
        return {key: _as_signed(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_as_signed(item) for item in value]
    if isinstance(value, int) and abs(value) > 2**53:
        value = float(value)
    return int(value) if isinstance(value, float) and value.is_integer() else value


def canonical_digest(document: Any) -> str:
    """sha256 hex of `document` as canonical JSON (sorted keys, no whitespace, UTF-8).

    A report and the predicate of its attestation have the same one."""
    document = _as_signed(document)
    raw = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def _playbook(report: Mapping[str, Any]) -> Mapping[str, Any]:
    """The first entry of the report's `playbooks`: the playbook the verdict is given on."""
    playbooks = report.get("playbooks")
    first = playbooks[0] if isinstance(playbooks, list) and playbooks else None
    return first if isinstance(first, Mapping) else {}


def report_policy(report: Mapping[str, Any]) -> VerdictDescriptor | None:
    """The playbook a regis report was judged on, as the VSA's policy.

    The playbook pulled from a registry (its `source`) is named by its URI and
    manifest digest. A local playbook has no URI: its `ruleset_hash` (what it enforces) is
    the digest. None when the report names neither: no verdict can say what it applied.
    """
    playbook = _playbook(report)
    name = playbook.get("playbook_name")
    name = name if isinstance(name, str) and name else None
    source = playbook.get("source")
    if isinstance(source, Mapping):
        uri, digest = source.get("uri"), source.get("digest")
        if isinstance(uri, str) and isinstance(digest, str) and digest.startswith("sha256:"):
            return VerdictDescriptor(uri=uri, digest=in_toto_digest(digest), name=name)
    ruleset = playbook.get("ruleset_hash")
    if isinstance(ruleset, str) and ruleset.startswith("sha256:") and len(ruleset) > 7:
        return VerdictDescriptor(digest=in_toto_digest(ruleset), name=name)
    return None


def admission_mismatch(report: Any, expected_digest: str) -> str | None:
    """Why `report` cannot back an admission of `expected_digest`, or None when it can.

    The report must have judged that digest (#376) and name the playbook it applied:
    the verdict written on it says which policy was checked (#389).
    """
    why = report_mismatch(report, expected_digest)
    if why is None and report_policy(report) is None:
        why = "the report does not name the playbook it was judged on (playbooks[0].ruleset_hash)"
    return why


def conclusion_mismatch(report: Mapping[str, Any], result: VerdictResult) -> str | None:
    """Why `report` contradicts a verdict of `result`, or None when it concludes the same.

    knock reads what regis concluded and derives nothing from the tier or the rules (ADR 0077).
    """
    conclusion = _playbook(report).get("conclusion")
    if conclusion == _CONCLUSION[result]:
        return None
    if conclusion is None:
        return (
            f"the report carries no conclusion, {result} needs {_CONCLUSION[result]!r}: "
            "mark the tiers of the playbook that accept an image (accepts, regis schemaVersion 9)"
        )
    return f"the report concludes {conclusion!r}, {result} needs {_CONCLUSION[result]!r}"


def report_versions(report: Mapping[str, Any]) -> dict[str, str]:
    """regis and each analyzer tool that ran, with its version (regis `producers`)."""
    versions: dict[str, str] = {}
    regis = report.get("version")
    if isinstance(regis, str) and regis:
        versions["regis"] = regis
    producers = report.get("producers")
    if isinstance(producers, Mapping):
        for producer in producers.values():
            if not isinstance(producer, Mapping):
                continue
            tool, version = producer.get("tool"), producer.get("tool_version")
            if isinstance(tool, str) and tool and isinstance(version, str) and version:
                versions.setdefault(tool, version)
    return versions


def report_tier(report: Mapping[str, Any]) -> str | None:
    """The tier the playbook gave: its stable `tier_id`, else its `tier` label."""
    playbook = _playbook(report)
    for key in ("tier_id", "tier"):
        value = playbook.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _report_time(report: Mapping[str, Any]) -> datetime | None:
    """When the report was produced (`request.timestamp`), None when missing or unreadable."""
    request = report.get("request")
    stamp = request.get("timestamp") if isinstance(request, Mapping) else None
    if isinstance(stamp, str):
        try:
            parsed = datetime.fromisoformat(stamp)
        except ValueError:
            pass
        else:
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)
    return None


def report_postdated(report: Mapping[str, Any], now: datetime) -> str | None:
    """Why `report` is dated in the future of `now`, clocks tolerated, or None when it is not.

    Its date becomes the `timeVerified` of the verdict, which readers refuse in the future.
    """
    produced = _report_time(report)
    if produced is None or produced - now <= CLOCK_TOLERANCE:
        return None
    return f"the report is dated in the future: {produced.isoformat()}, it is {now.isoformat()}"


def report_verdict(
    *,
    report: Mapping[str, Any],
    result: VerdictResult,
    repository: str,
    digest: str,
    verifier_id: str,
    now: datetime,
    report_attestation: str = "",
) -> VerificationSummary:
    """The VSA of a judgment: the orchestrator accepted or refused `digest` on `report`.

    An admission is always `PASSED`: a refusal leaves no subject in the destination. Only a
    re-judgment says `FAILED`. `report_attestation` is the digest of the report's attestation
    manifest, when the signer reported it.
    """
    policy = report_policy(report)
    if policy is None:
        raise ValueError("the report does not name the playbook it was judged on")
    tier = report_tier(report)
    report_input = VerdictDescriptor(
        name=REPORT_PREDICATE_TYPE,
        digest={"sha256": canonical_digest(dict(report))},
        uri=resource_uri(repository, report_attestation) if report_attestation else None,
    )
    return VerificationSummary(
        verifier=Verifier(id=verifier_id, version=report_versions(report)),
        # The analysis, not the signature: a verdict is never younger than its findings.
        timeVerified=(_report_time(report) or now).isoformat(),
        timestamp=now.isoformat(),
        resourceUri=resource_uri(repository, digest),
        policy=policy,
        inputAttestations=[report_input],
        verificationResult=result,
        verifiedLevels=_levels(result, tier),
    )


def _levels(result: VerdictResult, tier: str | None = None) -> list[str]:
    """`verifiedLevels`: the tier of a passed verdict, `FAILED` for a failed one (VSA v1)."""
    if result == FAILED:
        return [FAILED]
    return [tier_level(tier)] if tier else []


def cites(verdict: ReadVerdict, report: Mapping[str, Any]) -> bool:
    """Whether `verdict` was reached on `report`, playbook included: the digest covers both."""
    digest = canonical_digest(dict(report))
    return any(
        i.name == REPORT_PREDICATE_TYPE and i.digest.get("sha256") == digest
        for i in verdict.input_attestations
    )


def scan_verdict(
    *,
    repository: str,
    digest: str,
    verifier_id: str,
    scanner_name: str,
    scanner_version: str,
    fail_on: str,
    passed: bool,
    scan_referrer: str,
    now: datetime,
) -> VerificationSummary:
    """The VSA of `knock attach --fail-on`: the scan report judged against a threshold."""
    result: VerdictResult = PASSED if passed else FAILED
    return VerificationSummary(
        verifier=Verifier(
            id=verifier_id,
            version={scanner_name: scanner_version} if scanner_name and scanner_version else {},
        ),
        timeVerified=now.isoformat(),
        timestamp=now.isoformat(),
        resourceUri=resource_uri(repository, digest),
        policy=VerdictDescriptor(uri=f"{FAIL_ON_POLICY_URI}#{fail_on}", name=f"fail-on {fail_on}"),
        inputAttestations=[
            VerdictDescriptor(
                uri=resource_uri(repository, scan_referrer),
                digest=in_toto_digest(scan_referrer),
                name=scanner_name or None,
            )
        ],
        verificationResult=result,
        verifiedLevels=_levels(result),
    )


def build_verdict_statement(
    *, subject_name: str, subject_digest: str, verdict: VerificationSummary
) -> dict[str, Any]:
    """The in-toto Statement of a verdict, on the judged digest."""
    return {
        "_type": STATEMENT_TYPE,
        "subject": [{"name": subject_name, "digest": in_toto_digest(subject_digest)}],
        "predicateType": VSA_PREDICATE_TYPE,
        "predicate": verdict.model_dump(by_alias=True, exclude_none=True),
    }


def read_verdicts(predicates: Iterable[Any]) -> list[ReadVerdict]:
    """The verified VSA predicates a reader can use; anything unreadable is dropped.

    Fail-closed: a dropped predicate is a verdict the reader never saw, never a pass.
    """
    out: list[ReadVerdict] = []
    for predicate in predicates:
        try:
            verdict = ReadVerdict.model_validate(predicate)
        except ValidationError:
            continue
        naive = {
            name: moment.replace(tzinfo=UTC)
            for name in ("time_verified", "signed_at")
            if (moment := getattr(verdict, name)) is not None and moment.tzinfo is None
        }
        out.append(verdict.model_copy(update=naive) if naive else verdict)
    return out


def verdict_json_schema() -> dict[str, Any]:
    """Published JSON Schema of the VSA as knock writes it. Derived from the model."""
    return VerificationSummary.model_json_schema(by_alias=True)
