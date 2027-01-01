"""An image admitted where it already was, without a copy (#435, ADR 0079).

Such an image was judged, accepted and signed, like any admitted image. knock did not place it, so
it carries no stamp and no lineage, and knock claims neither. What says so is signed: an absence
proves nothing to a reader, since a stamp can also be lost or removed.

The predicate is in-toto's SCAI attribute report, as for an exception: a reader of one never takes
it for the other.

Pure: no I/O, no clock.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict

from knock.domain.attestation import STATEMENT_TYPE, in_toto_digest
from knock.domain.placement_exception import SCAI_PREDICATE_TYPE

IN_PLACE_ATTRIBUTE: Final = "ADMITTED_IN_PLACE"

_BY_DIGEST = re.compile(r"(?P<repository>[^@\s]+/[^@:\s]+)@(?P<digest>sha256:[0-9a-f]{64})")


class InPlaceAttribute(BaseModel):
    """The SCAI attribute assertion knock writes: knock did not place this image."""

    model_config = ConfigDict(extra="forbid")

    attribute: Literal["ADMITTED_IN_PLACE"] = IN_PLACE_ATTRIBUTE


class InPlaceReport(BaseModel):
    """A SCAI v0.3 attribute report, as knock writes it on an image admitted in place."""

    model_config = ConfigDict(extra="forbid")

    attributes: list[InPlaceAttribute]


def build_in_place_statement(*, subject_name: str, subject_digest: str) -> dict[str, Any]:
    """The in-toto Statement that says the image was admitted where it was."""
    return {
        "_type": STATEMENT_TYPE,
        "subject": [{"name": subject_name, "digest": in_toto_digest(subject_digest)}],
        "predicateType": SCAI_PREDICATE_TYPE,
        "predicate": InPlaceReport(attributes=[InPlaceAttribute()]).model_dump(),
    }


def says_in_place(predicates: Iterable[Any]) -> bool:
    """Whether one of these verified SCAI predicates says that the image was admitted in place."""
    for predicate in predicates:
        attributes = predicate.get("attributes") if isinstance(predicate, dict) else None
        for entry in attributes if isinstance(attributes, list) else []:
            if isinstance(entry, dict) and entry.get("attribute") == IN_PLACE_ATTRIBUTE:
                return True
    return False


def split_digest_ref(ref: str) -> tuple[str, str] | None:
    """`registry/repository@sha256:…` -> its repository and digest. None for anything else: a tag
    may move between the analysis and the signature."""
    match = _BY_DIGEST.fullmatch(ref)
    return (match["repository"], match["digest"]) if match else None


def is_declared(repository: str, prefixes: Sequence[str]) -> bool:
    """Whether one of `prefixes`, each a host, a namespace or a repository, holds `repository`."""
    return any(f"{repository}/".startswith(f"{prefix}/") for prefix in prefixes)


def in_place_report_json_schema() -> dict[str, Any]:
    """Published JSON Schema of the in-place attestation's predicate. Derived from the model."""
    return InPlaceReport.model_json_schema(mode="serialization")
