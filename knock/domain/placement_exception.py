"""An image placed by exception: a person places it despite its verdict (#421).

Such an image is *placed*, not *admitted* (ADR 0072): knock signs neither the image nor a
verdict. What it signs is the decision, so that a reader can tell this image from one placed
without any: who decided, why, and when.

The predicate is in-toto's SCAI attribute report. An attribute holds under `conditions`, whose
content SCAI leaves to the producer: here the person, the rationale and the date. A SLSA VSA
cannot say it: it has no field for a person, and a `PASSED` one would claim a verdict nobody gave.

Pure: no I/O, no clock. The date is the one the person wrote, not the time of the placement.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Annotated, Any, Final, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from knock.domain.attestation import STATEMENT_TYPE, in_toto_digest

SCAI_PREDICATE_TYPE = "https://in-toto.io/attestation/scai/v0.3"
EXCEPTION_ATTRIBUTE: Final = "PLACED_BY_EXCEPTION"

_Said = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class PlacementException(BaseModel):
    """The decision of a person to place an image despite its verdict."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    by: _Said = Field(description="The person who decided.")
    why: _Said = Field(description="The rationale of the decision.")
    at: AwareDatetime = Field(
        description="When the person decided: an RFC 3339 date and time, with its time zone."
    )


class ExceptionAttribute(BaseModel):
    """The SCAI attribute assertion knock writes."""

    model_config = ConfigDict(extra="forbid")

    attribute: Literal["PLACED_BY_EXCEPTION"] = EXCEPTION_ATTRIBUTE
    conditions: PlacementException


class ExceptionReport(BaseModel):
    """A SCAI v0.3 attribute report, as knock writes it on an image placed by exception."""

    model_config = ConfigDict(extra="forbid")

    attributes: list[ExceptionAttribute]


class _ReadException(PlacementException):
    """Read back leniently: a SCAI consumer must ignore the fields it does not know."""

    model_config = ConfigDict(frozen=True, extra="ignore")


def build_exception_statement(
    *, subject_name: str, subject_digest: str, exception: PlacementException
) -> dict[str, Any]:
    """The in-toto Statement of an exception, on the placed digest."""
    report = ExceptionReport(attributes=[ExceptionAttribute(conditions=exception)])
    return {
        "_type": STATEMENT_TYPE,
        "subject": [{"name": subject_name, "digest": in_toto_digest(subject_digest)}],
        "predicateType": SCAI_PREDICATE_TYPE,
        "predicate": report.model_dump(mode="json"),
    }


def read_exceptions(predicates: Iterable[Any]) -> list[PlacementException]:
    """The exceptions in verified SCAI predicates. Another attribute, or an exception that does
    not say who, why and when, is dropped: a reader never takes it for a decision."""
    out: list[PlacementException] = []
    for predicate in predicates:
        attributes = predicate.get("attributes") if isinstance(predicate, dict) else None
        for entry in attributes if isinstance(attributes, list) else []:
            if not isinstance(entry, dict) or entry.get("attribute") != EXCEPTION_ATTRIBUTE:
                continue
            try:
                out.append(_ReadException.model_validate(entry.get("conditions")))
            except ValidationError:
                continue
    return out


def exception_report_json_schema() -> dict[str, Any]:
    """Published JSON Schema of the exception attestation's predicate. Derived from the model."""
    return ExceptionReport.model_json_schema(mode="serialization")
