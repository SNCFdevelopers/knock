"""Port for signing + attaching an in-toto attestation as an OCI referrer, and for
signing the image itself at admission.

The domain builds the Statement (pure, `domain/attestation.py`); this port signs it
(DSSE) and attaches it to the subject digest. Like every port: a typing.Protocol +
a frozen data model, never importing from knock.adapters.*.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class AttestationRef:
    predicate_type: str  # the predicateType that was attested
    referrer_digest: str  # the attestation manifest digest, best-effort ("" if unknown)


class AttestorPort(Protocol):
    def attest(self, subject_ref: str, statement: dict[str, Any]) -> AttestationRef:
        """Sign `statement` (DSSE) and attach it as a referrer to `subject_ref`."""
        ...

    def predicates(self, subject_ref: str, predicate_type: str) -> list[dict[str, Any]]:
        """The predicates of every signature-verified attestation of `predicate_type` on the
        subject, as signed, in no particular order. Empty = cosign ran, nothing verifiable.
        Raises only when cosign cannot run."""
        ...

    def trusted_predicates(self, subject_ref: str, predicate_type: str) -> list[dict[str, Any]]:
        """`predicates`, signed by this signer, the admission signer or a configured
        verdict signer.

        Raises when the attestations of one signer could not be read: what it says may
        overrule the others, so an unread signer is never an absent one."""
        ...

    def has_attestation(self, subject_ref: str, predicate_type: str) -> bool:
        """Whether a signature-verified attestation of `predicate_type` is attached to the
        subject. It reads nothing from the predicate."""
        ...

    def sign(self, subject_ref: str) -> None:
        """Sign the image `subject_ref` itself (not a predicate) — the act of admission."""
        ...

    def verify_signature(self, subject_ref: str) -> bool:
        """True iff `subject_ref` carries a verified *image* signature by the admission signer:
        the one configured as such, else this signer. A verdict signer never counts.

        An attestation alone must not count (cosign v3 stores both as the same bundle type).
        False = cosign read the image and found none. Raises when it could not tell.
        """
        ...
