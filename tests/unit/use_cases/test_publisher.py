"""Use case: the one module that writes a version's tag, after admission when there is one."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from knock.domain.admission import AcceptedReport
from knock.domain.admission_report import REPORT_PREDICATE_TYPE
from knock.domain.attestation import DEFAULT_BUILDER_ID
from knock.domain.placement_exception import SCAI_PREDICATE_TYPE, PlacementException
from knock.domain.verdict import VSA_PREDICATE_TYPE
from knock.errors import CosignError, InternalError, RegctlError
from knock.ports.attestor import AttestationRef
from knock.use_cases.publisher import LandedImage, Publisher
from tests.fakes.attestor import FakeAttestor
from tests.fakes.registry import FakeRegistryPort

NOW = datetime(2027, 1, 1, tzinfo=UTC)
D = "sha256:" + "a" * 64
IMAGE = LandedImage(repository="reg.local/demo/redis", tag="7.2.5", digest=D)
TAG_WRITE = (f"reg.local/demo/redis@{D}", "reg.local/demo/redis:7.2.5")
JUDGED = AcceptedReport.accept(
    {
        "request": {"digest": D},
        "playbooks": [{"ruleset_hash": "sha256:" + "f" * 64, "conclusion": "accepted"}],
    },
    D,
    now=NOW,
)


class _Attestor(FakeAttestor):
    """Journals the admission writes in one list, and fails at the named one."""

    def __init__(self, registry: FakeRegistryPort, fail_at: str = "", **over: Any) -> None:
        super().__init__(**over)
        self.steps: list[str] = []
        self._registry = registry
        self._fail_at = fail_at

    def _step(self, name: str) -> None:
        assert self._registry.copied == [], "the tag was written before the admission ended"
        if name == self._fail_at:
            raise CosignError(f"{name} down")
        self.steps.append(name)

    def attest(self, subject_ref: str, statement: dict[str, Any]) -> AttestationRef:
        self._step(statement["predicateType"])
        return super().attest(subject_ref, statement)

    def sign(self, subject_ref: str) -> None:
        self._step("signature")
        super().sign(subject_ref)


def _publisher(
    registry: FakeRegistryPort, attestor: FakeAttestor | None, verifier_id: str = "knock://test"
) -> Publisher:
    return Publisher(registry=registry, attestor=attestor, verifier_id=verifier_id, now=NOW)


def test_place_writes_the_tag_and_signs_nothing() -> None:
    registry = FakeRegistryPort()
    attestor = _Attestor(registry)
    _publisher(registry, attestor).place(IMAGE)
    assert registry.copied == [TAG_WRITE]
    assert attestor.steps == [] and attestor.signature_verified == []


def test_admit_attests_the_report_then_the_verdict_then_signs_then_tags() -> None:
    registry = FakeRegistryPort()
    attestor = _Attestor(registry)
    _publisher(registry, attestor).admit(IMAGE, JUDGED)

    assert attestor.steps == [REPORT_PREDICATE_TYPE, VSA_PREDICATE_TYPE, "signature"]
    assert registry.copied == [TAG_WRITE]
    assert attestor.signed == [IMAGE.by_digest]
    (report_ref, report), (verdict_ref, verdict) = attestor.attested
    assert report_ref == verdict_ref == IMAGE.by_digest
    assert report["predicate"] == JUDGED.content
    assert report["subject"][0]["name"] == verdict["subject"][0]["name"] == IMAGE.by_tag
    # the verdict cites the attestation the report was just signed in
    [cited] = verdict["predicate"]["inputAttestations"]
    assert cited["uri"] == "oci://reg.local/demo/redis@sha256:fakeattestation"
    assert verdict["predicate"]["verifier"]["id"] == "knock://test"


def test_the_verifier_defaults_to_knock() -> None:
    registry = FakeRegistryPort()
    attestor = FakeAttestor()
    _publisher(registry, attestor, verifier_id="").admit(IMAGE, JUDGED)
    assert attestor.attested[-1][1]["predicate"]["verifier"]["id"] == DEFAULT_BUILDER_ID


@pytest.mark.parametrize("step", [REPORT_PREDICATE_TYPE, VSA_PREDICATE_TYPE, "signature"])
def test_a_failed_admission_writes_no_tag(step: str) -> None:
    registry = FakeRegistryPort()
    attestor = _Attestor(registry, fail_at=step)
    with pytest.raises(CosignError):
        _publisher(registry, attestor).admit(IMAGE, JUDGED)
    assert attestor.signed == []
    assert registry.copied == [] and registry.deleted == []


def test_an_image_already_signed_only_gets_its_tag() -> None:
    registry = FakeRegistryPort()
    attestor = _Attestor(registry, image_signed=True)
    _publisher(registry, attestor).admit(IMAGE, JUDGED)
    assert attestor.steps == []
    assert registry.copied == [TAG_WRITE]


def test_a_tag_that_cannot_be_written_fails_the_publication() -> None:
    registry = FakeRegistryPort(fail_copy={IMAGE.by_tag})
    with pytest.raises(RegctlError):
        _publisher(registry, FakeAttestor()).admit(IMAGE, JUDGED)


def test_admit_without_a_signer_writes_nothing() -> None:
    registry = FakeRegistryPort()
    with pytest.raises(InternalError, match="without a signer"):
        _publisher(registry, None).admit(IMAGE, JUDGED)
    assert registry.copied == []


EXCEPTION = PlacementException.model_validate(
    {"by": "jane.doe", "why": "fix due next week", "at": "2026-12-31T09:00:00Z"}
)


def test_an_exception_is_attested_before_the_tag_and_nothing_is_signed() -> None:
    registry = FakeRegistryPort()
    attestor = _Attestor(registry)
    _publisher(registry, attestor).place_by_exception(IMAGE, EXCEPTION)
    assert attestor.steps == [SCAI_PREDICATE_TYPE]
    assert attestor.attested[0][0] == IMAGE.by_digest
    assert registry.copied == [TAG_WRITE]


def test_an_exception_without_a_signer_writes_nothing() -> None:
    registry = FakeRegistryPort()
    with pytest.raises(InternalError, match="without a signer"):
        _publisher(registry, None).place_by_exception(IMAGE, EXCEPTION)
    assert registry.copied == []
