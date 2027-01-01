"""The exchange of `knock sign-verdicts` (#420).

An orchestrator judged placed images again: it replayed a changed playbook on the reports it
kept, or analyzed the images anew. It hands knock a `Rejudgments` document, which names each
placed digest, the regis report and the result. knock signs one verdict per entry and answers
with a `SignedVerdicts` document. It places nothing, writes no tag and signs no image.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import ConfigDict, Field, model_validator

from knock.domain.admission import RefusalReason
from knock.domain.gate import Evidence
from knock.domain.mirror_policy import _CamelModel
from knock.domain.verdict import VerdictResult

VerdictStatus = Literal["signed", "unchanged", "absent", "refused", "failed"]
# `not-admitted`: a re-judgment confirms or withdraws an admission, it never replaces one.
VerdictRefusal = RefusalReason | Literal["not-admitted"]


class Rejudgment(_CamelModel):
    """One placed image, judged again."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    destination: str = Field(
        description="Repository the image is placed in, e.g. `harbor.corp/hub/redis`. No tag.",
        pattern=r"^[^@\s]+/[^@:\s]+$",
    )
    digest: str = Field(
        description="Digest of the placed image, which the verdict is signed on.",
        pattern=r"^sha256:[0-9a-f]{64}$",
    )
    result: VerdictResult = Field(
        description=(
            "What the orchestrator decided on the report. knock judges nothing, and refuses a "
            "result that the report does not conclude: `PASSED` needs `accepted`, `FAILED` needs "
            "`refused`."
        )
    )
    evidence: Evidence = Field(
        description=(
            "The regis report that holds the new judgment. It must be about the placed digest, "
            "or about the source whose verdict the image inherits."
        )
    )

    @property
    def key(self) -> tuple[str, str]:
        return self.destination, self.digest


class Rejudgments(_CamelModel):
    """What `knock sign-verdicts --rejudgments` reads."""

    api_version: Literal["knock.io/v1alpha1"] = "knock.io/v1alpha1"
    kind: Literal["Rejudgments"] = "Rejudgments"
    entries: list[Rejudgment] = Field(default_factory=list)

    @model_validator(mode="after")
    def _one_judgment_per_image(self) -> Rejudgments:
        # The last verdict signed wins: two entries for one image would race for it.
        seen: set[tuple[str, str]] = set()
        for entry in self.entries:
            if entry.key in seen:
                raise ValueError(f"{entry.destination}@{entry.digest} is judged twice")
            seen.add(entry.key)
        return self


class SignedVerdict(_CamelModel):
    """What knock did with one entry."""

    model_config = ConfigDict(frozen=True)

    destination: str
    digest: str
    result: VerdictResult
    status: VerdictStatus = Field(
        description=(
            "`signed`; `unchanged`: the last verdict already says this on this report, nothing "
            "was signed; `absent`: the registry no longer holds the digest; `refused`: the "
            "verdict cannot be signed on this image, see `reason`; `failed`: an operational "
            "failure, to be retried."
        )
    )
    reason: VerdictRefusal | None = Field(
        default=None,
        description=(
            "Why an entry was refused. `report-missing`, `report-mismatch`: the report cannot back "
            "a verdict on this image; `report-future-dated`: the report is dated after the clock "
            "of knock; `conclusion-mismatch`: the report concludes otherwise, or "
            "carries no conclusion; `not-admitted`: the entry says `PASSED`, and the image "
            "carries no signature of the admission signer."
        ),
    )
    message: str | None = Field(
        default=None, description="Why an entry was refused or failed, for a person."
    )


class SignedVerdicts(_CamelModel):
    """What `knock sign-verdicts --out` writes, one entry per entry read, in the same order."""

    api_version: Literal["knock.io/v1alpha1"] = "knock.io/v1alpha1"
    kind: Literal["SignedVerdicts"] = "SignedVerdicts"
    entries: list[SignedVerdict] = Field(default_factory=list)


def rejudgments_json_schema() -> dict[str, Any]:
    return Rejudgments.model_json_schema(by_alias=True)


def signed_verdicts_json_schema() -> dict[str, Any]:
    return SignedVerdicts.model_json_schema(by_alias=True)
