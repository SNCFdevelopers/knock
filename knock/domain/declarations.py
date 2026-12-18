"""Build and read back the operator's declarations attestation, for regis.

regis owns the predicate type (its ADR local/0023): a signed in-toto attestation, attached to
the analyzed digest as a referrer, carries the analyzer inputs an operator declares, in the
shape of regis `--meta` (`analyzers.<analyzer>.<field>`). regis trusts it only when cosign
verifies it for the signer it is configured with, and reads the most recent one.

knock writes it from a policy's `declarations`, and writes it again when they change, without
placing the image again. Pure — no subprocess, no os.environ, like attestation.py.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from knock.domain.attestation import STATEMENT_TYPE, in_toto_digest

DECLARATIONS_PREDICATE_TYPE = "https://regis.dev/predicate/declarations/v1"

# The annotation cosign v3 writes on the referrer manifest of an attestation bundle. It
# names the predicate type without fetching the bundle: knock reads it to skip the cosign
# call on a digest that never carried declarations.
BUNDLE_PREDICATE_TYPE_KEY = "dev.sigstore.bundle.predicateType"

Analyzers = dict[str, dict[str, str]]


class DeclarationsPredicate(BaseModel):
    """What the operator declares about one digest, as regis `--meta` takes it."""

    # Read back leniently: regis owns the type and may add keys knock does not write.
    model_config = ConfigDict(extra="ignore")

    analyzers: Analyzers = Field(default_factory=dict)
    # When knock attested. Several verified attestations may sit on one digest; the most
    # recent wins, and a key-signed bundle carries no transparency-log time to order them.
    attested_at: str


def build_declarations_statement(
    *, subject_name: str, subject_digest: str, analyzers: Analyzers, attested_at: str
) -> dict[str, Any]:
    """The in-toto Statement declaring `analyzers` for the placed digest.

    An empty `analyzers` is a statement too: it retracts what an earlier one declared.
    """
    predicate = DeclarationsPredicate(analyzers=analyzers, attested_at=attested_at)
    return {
        "_type": STATEMENT_TYPE,
        "subject": [{"name": subject_name, "digest": in_toto_digest(subject_digest)}],
        "predicateType": DECLARATIONS_PREDICATE_TYPE,
        "predicate": predicate.model_dump(),
    }


def current_declarations(predicates: list[dict[str, Any]]) -> Analyzers | None:
    """What the most recent of the verified `predicates` declares; None when none reads.

    A predicate that does not parse is skipped, as regis would skip it.
    """
    parsed: list[DeclarationsPredicate] = []
    for raw in predicates:
        try:
            parsed.append(DeclarationsPredicate.model_validate(raw))
        except ValidationError:
            continue
    if not parsed:
        return None
    # ISO-8601 in UTC, as knock writes it, sorts as text
    return max(parsed, key=lambda p: p.attested_at).analyzers


def declarations_changed(wanted: Analyzers, current: Analyzers | None) -> bool:
    """Whether the digest needs a new attestation for regis to read `wanted`.

    Nothing attested and nothing wanted is no change: an empty statement only retracts.
    """
    if current is None:
        return bool(wanted)
    return current != wanted


def may_carry_declarations(referrer_annotations: list[dict[str, str]]) -> bool:
    """Whether one of a digest's referrers is an attestation of the declarations type."""
    return any(
        a.get(BUNDLE_PREDICATE_TYPE_KEY) == DECLARATIONS_PREDICATE_TYPE
        for a in referrer_annotations
    )
