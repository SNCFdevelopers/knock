"""The last step of every placement: write the tag, after admission or the exception, if any.

`reconcile` and `promote` each bring an image to its repository by digest, with its stamp, SBOM
and attestations. They hand it here, the only module that writes a version's tag, so one place
knows what admission signs, in which order, and that the tag comes last (ADR 0073). A failure
raises before the tag is written: there is never anything to take back.

`knock admit` brings nothing: the image is already there, and no tag is written (ADR 0079).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from knock.domain.admission import AcceptedReport
from knock.domain.admission_report import build_report_statement
from knock.domain.attestation import DEFAULT_BUILDER_ID
from knock.domain.in_place import build_in_place_statement
from knock.domain.placement_exception import PlacementException, build_exception_statement
from knock.domain.verdict import PASSED, build_verdict_statement, report_verdict
from knock.errors import InternalError
from knock.ports.attestor import AttestorPort
from knock.ports.registry import RegistryPort


@dataclass(frozen=True)
class LandedImage:
    """An image already in its repository by digest, and the tag meant to name it."""

    repository: str
    tag: str
    digest: str

    @property
    def by_digest(self) -> str:
        return f"{self.repository}@{self.digest}"

    @property
    def by_tag(self) -> str:
        return f"{self.repository}:{self.tag}"


@dataclass(frozen=True)
class Publisher:
    registry: RegistryPort
    attestor: AttestorPort | None
    verifier_id: str  # "" ⇒ DEFAULT_BUILDER_ID
    now: datetime

    def place(self, image: LandedImage) -> None:
        """Write the tag. The image is placed, not admitted: nothing says it was judged."""
        self.registry.copy(image.by_digest, image.by_tag)

    def place_by_exception(self, image: LandedImage, exception: PlacementException) -> None:
        """Attest the exception, write the tag. The image is placed, not admitted: neither it
        nor a verdict is signed."""
        if self.attestor is None:
            # `plan` refuses an exception without a signer up front.
            raise InternalError(f"{image.by_digest} is placed by exception without a signer")
        self.attestor.attest(
            image.by_digest,
            build_exception_statement(
                subject_name=image.by_tag, subject_digest=image.digest, exception=exception
            ),
        )
        self.place(image)

    def admit(self, image: LandedImage, judged: AcceptedReport) -> None:
        """Attest the report and the verdict reached on it, sign the image, write the tag.

        An image that already carries a verified signature goes straight to its tag: an earlier
        run was interrupted there, and the signature is only ever written after the attestations.
        """
        if self.attestor is None:
            # Both callers refuse an `admit: true` policy without a signer up front.
            raise InternalError(f"{image.by_digest} reached admission without a signer")
        if not self.attestor.verify_signature(image.by_digest):
            self._sign(self.attestor, image.repository, image.digest, image.by_tag, judged)
        self.place(image)

    def admit_in_place(self, repository: str, digest: str, judged: AcceptedReport) -> None:
        """Say that knock did not place the image, then sign what an admission signs. No tag."""
        if self.attestor is None:
            raise InternalError(f"{repository}@{digest} reached admission without a signer")
        name = f"{repository}@{digest}"
        self.attestor.attest(
            name, build_in_place_statement(subject_name=name, subject_digest=digest)
        )
        self._sign(self.attestor, repository, digest, name, judged)

    def _sign(
        self,
        attestor: AttestorPort,
        repository: str,
        digest: str,
        name: str,
        judged: AcceptedReport,
    ) -> None:
        by_digest = f"{repository}@{digest}"
        # What the admission was judged on (#376), then the verdict, a SLSA VSA that cites that
        # attestation (#389). The signature comes last: it says both are there.
        ref = attestor.attest(
            by_digest,
            build_report_statement(subject_name=name, subject_digest=digest, report=judged.content),
        )
        attestor.attest(
            by_digest,
            build_verdict_statement(
                subject_name=name,
                subject_digest=digest,
                verdict=report_verdict(
                    report=judged.content,
                    result=PASSED,
                    repository=repository,
                    digest=digest,
                    verifier_id=self.verifier_id or DEFAULT_BUILDER_ID,
                    now=self.now,
                    report_attestation=ref.referrer_digest,
                ),
            ),
        )
        attestor.sign(by_digest)
