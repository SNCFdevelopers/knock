from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from knock.adapters.local_archiver import LocalArchiver
from knock.config import CACertSource, PackageMirror, RegistryConfig
from knock.domain.attestation import (
    COSIGN_ATTESTATION_ARTIFACT_TYPE,
    DEPENDENCY_PREDICATE_TYPE,
    PROVENANCE_PREDICATE_TYPE,
    TRANSFORM_BUILD_TYPE,
)
from knock.domain.mirror_policy import MirrorPolicy, parse_mirror_policy
from knock.errors import ConfigError, CosignError
from knock.ports.attestor import AttestationRef
from knock.ports.registry import ImageInfo, Referrer
from knock.use_cases.reconcile import reconcile_policies
from knock.use_cases.report import Operation, RunReport
from tests.fakes.attestor import FakeAttestor
from tests.fakes.gate import approve_all
from tests.fakes.image_builder import FakeImageBuilder
from tests.fakes.registry import FakeRegistryPort
from tests.fakes.reporter import FakeReporter
from tests.fakes.sbom_generator import FakeSbomGenerator
from tests.fakes.source import FakeSourcePort

NOW = datetime(2026, 6, 11, tzinfo=UTC)


def _hardened_policy() -> MirrorPolicy:
    return parse_mirror_policy(Path("docs/examples/hardened/redis.yml").read_text())


def _copy_policy() -> MirrorPolicy:
    return parse_mirror_policy(
        """
apiVersion: knock.io/v1alpha1
kind: MirrorPolicy
metadata: { name: busybox-copy }
spec:
  artifactType: image
  source: { registry: docker.io, repository: library/busybox }
  imports:
    - name: stable
      tags: { includeRegex: "^1\\\\.36\\\\.0$" }
      destinations: [{ project: demo, repository: busybox }]
"""
    )


def _run(policy: MirrorPolicy, registry: FakeRegistryPort, **over: object) -> RunReport:
    kwargs: dict[str, object] = dict(
        registry=registry,
        builder=FakeImageBuilder(),
        source=FakeSourcePort(),
        archiver=LocalArchiver(),
        roster={"local": RegistryConfig(host="reg.local")},
        ca_certs={"corp": CACertSource(pem="PEMDATA")},
        package_mirrors={"corp": PackageMirror(apt="https://mirror.corp")},
        build_platform="linux/amd64",
        now=NOW,
        label_prefix="io.knock",
        dry_run_tags=False,
        dry_run_deletions=False,
        reporter=FakeReporter(),
        attest_builder_id="https://knock.example/builders/main",
    )
    kwargs.update(over)
    return reconcile_policies([policy], **kwargs)  # type: ignore[arg-type]


def _run_gated(policy: MirrorPolicy, registry: FakeRegistryPort, **over: object) -> RunReport:
    """`--plan-out`, every operation judged and accepted, then `--apply-plan`."""
    gate = approve_all(
        lambda recording: _run(
            policy,
            registry,
            gate=recording,
            attestor=FakeAttestor(),
            dry_run_tags=True,
            dry_run_deletions=True,
        )
    )
    return _run(policy, registry, gate=gate, **over)


def _hardened_registry() -> FakeRegistryPort:
    src = "docker.io/library/redis"
    return FakeRegistryPort(
        tags={src: ["7.2.5"], "reg.local/hardened/redis": []},
        infos={f"{src}:7.2.5": ImageInfo(digest="sha256:src", created=NOW, annotations={})},
    )


def test_rebuild_attests_as_slsa_provenance() -> None:
    registry = _hardened_registry()
    builder = FakeImageBuilder()
    attestor = FakeAttestor()
    report = _run(_hardened_policy(), registry, builder=builder, attestor=attestor)

    assert report.totals.imported == 1
    assert builder.requests[0].provenance is True
    assert len(attestor.attested) == 1
    subject_ref, statement = attestor.attested[0]
    assert [subject_ref] == registry.stamped
    assert statement["predicateType"] == PROVENANCE_PREDICATE_TYPE
    bd = statement["predicate"]["buildDefinition"]
    assert bd["buildType"] == TRANSFORM_BUILD_TYPE
    params = bd["externalParameters"]
    assert params["policy"] == "redis-hardened"
    assert params["import"] == "v7"
    assert [s["name"] for s in params["steps"]] == ["injectCA", "rewritePackageSources"]
    assert bd["resolvedDependencies"] == [
        {"uri": "oci://docker.io/library/redis", "digest": {"sha256": "src"}, "name": "source"}
    ]
    builder_id = statement["predicate"]["runDetails"]["builder"]["id"]
    assert builder_id == "https://knock.example/builders/main"


def test_copy_path_signs_a_dependency_ingestion_statement() -> None:
    # A copy variant (no transform) importing a NEW tag must produce ONE attest call,
    # in SLSA dependency/v1: a copy is not a build.
    src = "docker.io/library/busybox"
    registry = FakeRegistryPort(
        tags={src: ["1.36.0"], "reg.local/demo/busybox": []},
        infos={f"{src}:1.36.0": ImageInfo(digest="sha256:s", created=NOW, annotations={})},
    )
    builder = FakeImageBuilder()
    attestor = FakeAttestor()
    _run(_copy_policy(), registry, builder=builder, attestor=attestor)
    assert builder.requests == []  # copy path does not rebuild
    assert len(attestor.attested) == 1
    _subject, statement = attestor.attested[-1]
    assert statement["predicateType"] == DEPENDENCY_PREDICATE_TYPE
    assert statement["predicate"]["upstream"] == {
        "registry": "oci://docker.io",
        "name": "library/busybox",
        "version": "1.36.0",
        "digest": {"sha256": "s"},
    }


def test_skipped_unattested_tag_is_backfilled_once() -> None:
    # Tag already mirrored (source unchanged), NO existing attestation referrer seeded.
    # => exactly one attest call against the mirror's CURRENT digest, op kind "attested".
    src = "docker.io/library/busybox"
    dest_repo = "reg.local/demo/busybox"
    mirror_digest = "sha256:mirrordigest"
    registry = FakeRegistryPort(
        tags={src: ["1.36.0"], dest_repo: ["1.36.0"]},
        infos={
            f"{src}:1.36.0": ImageInfo(digest="sha256:s", created=NOW, annotations={}),
            f"{dest_repo}:1.36.0": ImageInfo(
                digest=mirror_digest,
                created=NOW,
                annotations={"org.opencontainers.image.base.digest": "sha256:s"},
            ),
        },
    )
    attestor = FakeAttestor()
    report = _run(_copy_policy(), registry, attestor=attestor)
    assert len(attestor.attested) == 1
    subject, _ = attestor.attested[0]
    assert subject == f"{dest_repo}@{mirror_digest}"
    ops = [op for v in report.policies[0].targets[0].variants for op in v.operations]
    assert any(op.kind == "attested" and op.error is None for op in ops)


def test_skipped_attested_tag_is_not_resigned() -> None:
    # Same as above but a cosign attestation referrer is already on the mirror tag =>
    # the tag classifies as attested and is NOT re-signed.
    src = "docker.io/library/busybox"
    dest_repo = "reg.local/demo/busybox"
    mirror_digest = "sha256:mirrordigest"
    referrers = {
        f"{dest_repo}:1.36.0": [
            Referrer(
                digest="sha256:bundle",
                artifact_type=COSIGN_ATTESTATION_ARTIFACT_TYPE,
                annotations={},
                subject_tag="1.36.0",
            )
        ]
    }
    registry = FakeRegistryPort(
        tags={src: ["1.36.0"], dest_repo: ["1.36.0"]},
        infos={
            f"{src}:1.36.0": ImageInfo(digest="sha256:s", created=NOW, annotations={}),
            f"{dest_repo}:1.36.0": ImageInfo(
                digest=mirror_digest,
                created=NOW,
                annotations={"org.opencontainers.image.base.digest": "sha256:s"},
            ),
        },
        referrers=referrers,
    )
    attestor = FakeAttestor()
    _run(_copy_policy(), registry, attestor=attestor)
    assert attestor.attested == []


def test_no_attestor_means_no_provenance() -> None:
    registry = _hardened_registry()
    builder = FakeImageBuilder()
    _run(_hardened_policy(), registry, builder=builder, attestor=None)
    assert builder.requests[0].provenance is False


def test_dry_run_does_not_attest() -> None:
    registry = _hardened_registry()
    attestor = FakeAttestor()
    _run(_hardened_policy(), registry, attestor=attestor, dry_run_tags=True, dry_run_deletions=True)
    assert attestor.attested == []


def test_attestation_failure_fails_the_operation() -> None:
    registry = _hardened_registry()
    report = _run(_hardened_policy(), registry, attestor=FakeAttestor(fail=True))
    assert report.status == "failed"
    op = report.policies[0].targets[0].variants[0].operations[0]
    assert op.error is not None
    assert op.error.type == "CosignError"
    assert op.error.exit_code == 2


def test_backfill_records_mirror_base_digest_not_current_source() -> None:
    # The mirror tag exists (base_digest = "sha256:old"), the source has since moved
    # to "sha256:new", but the push was RECENT (within the 7-day grace window) so the
    # tag is classified for signing (to_sign), NOT for update.
    # The backfill predicate must record source_digest == "sha256:old" (what the mirror
    # was actually derived from), NOT "sha256:new" (the current source).
    from datetime import timedelta

    from knock.domain.reconcile import DEFAULT_GRACE

    src = "docker.io/library/busybox"
    dest_repo = "reg.local/demo/busybox"
    mirror_digest = "sha256:mirrordigest"
    # Source moved very recently (well within the grace window) — classifies as "sign".
    recent_push = NOW - DEFAULT_GRACE + timedelta(hours=1)
    registry = FakeRegistryPort(
        tags={src: ["1.36.0"], dest_repo: ["1.36.0"]},
        infos={
            # Current source has a NEW digest
            f"{src}:1.36.0": ImageInfo(digest="sha256:new", created=recent_push, annotations={}),
            # Mirror was derived from the OLD digest
            f"{dest_repo}:1.36.0": ImageInfo(
                digest=mirror_digest,
                created=NOW,
                annotations={"org.opencontainers.image.base.digest": "sha256:old"},
            ),
        },
    )
    attestor = FakeAttestor()
    _run(_copy_policy(), registry, attestor=attestor)
    assert len(attestor.attested) == 1
    _subject, statement = attestor.attested[0]
    # Must record the OLD digest (what the mirror was derived from), not "sha256:new"
    assert statement["predicate"]["upstream"]["digest"] == {"sha256": "old"}


def test_backfill_attestation_failure_is_visible() -> None:
    # Tag already mirrored (source unchanged), NO existing attestation referrer seeded,
    # but the attestor is configured to fail => the backfill attempt must surface a
    # FAILED "attested" operation (no silent gap).
    src = "docker.io/library/busybox"
    dest_repo = "reg.local/demo/busybox"
    mirror_digest = "sha256:mirrordigest"
    registry = FakeRegistryPort(
        tags={src: ["1.36.0"], dest_repo: ["1.36.0"]},
        infos={
            f"{src}:1.36.0": ImageInfo(digest="sha256:s", created=NOW, annotations={}),
            f"{dest_repo}:1.36.0": ImageInfo(
                digest=mirror_digest,
                created=NOW,
                annotations={"org.opencontainers.image.base.digest": "sha256:s"},
            ),
        },
    )
    report = _run(_copy_policy(), registry, attestor=FakeAttestor(fail=True))
    ops = [op for v in report.policies[0].targets[0].variants for op in v.operations]
    attested_ops = [op for op in ops if op.kind == "attested"]
    assert len(attested_ops) == 1
    assert attested_ops[0].error is not None


# --- image signature at admission (spec.admit) ---


def _admitted(policy: MirrorPolicy) -> MirrorPolicy:
    return policy.model_copy(update={"spec": policy.spec.model_copy(update={"admit": True})})


def _busybox_registry(mirror_tags: list[str] | None = None, **over: object) -> FakeRegistryPort:
    src = "docker.io/library/busybox"
    dest_repo = "reg.local/demo/busybox"
    infos = {f"{src}:1.36.0": ImageInfo(digest="sha256:s", created=NOW, annotations={})}
    for tag in mirror_tags or []:
        infos[f"{dest_repo}:{tag}"] = ImageInfo(
            digest="sha256:mirrordigest",
            created=NOW,
            annotations={"org.opencontainers.image.base.digest": "sha256:s"},
        )
    return FakeRegistryPort(
        tags={src: ["1.36.0"], dest_repo: list(mirror_tags or [])},
        infos=infos,
        **over,  # type: ignore[arg-type]
    )


def test_admitted_import_signs_the_attested_digest() -> None:
    attestor = FakeAttestor()
    _run_gated(_admitted(_copy_policy()), _busybox_registry(), attestor=attestor)
    assert len(attestor.signed) == 1
    assert attestor.signed[0] == attestor.attested[0][0]  # the stamped output digest


def test_admitted_rebuild_signs_the_attested_digest() -> None:
    attestor = FakeAttestor()
    _run_gated(_admitted(_hardened_policy()), _hardened_registry(), attestor=attestor)
    assert attestor.signed == [attestor.attested[0][0]]


def test_non_admitted_import_is_attested_but_never_signed() -> None:
    attestor = FakeAttestor()
    _run(_copy_policy(), _busybox_registry(), attestor=attestor)
    assert len(attestor.attested) == 1
    assert attestor.signed == []


class _AttestFails(FakeAttestor):
    def attest(self, subject_ref: str, statement: dict[str, object]) -> AttestationRef:
        raise CosignError("attest down")


def test_attestation_failure_leaves_admitted_image_unsigned() -> None:
    attestor = _AttestFails()
    report = _run_gated(_admitted(_copy_policy()), _busybox_registry(), attestor=attestor)
    assert report.status == "failed"
    assert attestor.signed == []


def test_sign_failure_fails_the_operation() -> None:
    class _SignFails(FakeAttestor):
        def sign(self, subject_ref: str) -> None:
            raise CosignError("sign down")

    report = _run_gated(_admitted(_copy_policy()), _busybox_registry(), attestor=_SignFails())
    op = report.policies[0].targets[0].variants[0].operations[0]
    assert op.error is not None and op.error.type == "CosignError"


# --- the tag is written last (ADR 0073) ---

_BUSYBOX = "reg.local/demo/busybox"


class _SignFails(FakeAttestor):
    def sign(self, subject_ref: str) -> None:
        raise CosignError("sign down")


def _only_op(report: RunReport) -> Operation:
    [op] = report.policies[0].targets[0].variants[0].operations
    return op


def _with_alias(policy: MirrorPolicy) -> MirrorPolicy:
    imp = policy.spec.imports[0]
    tags = imp.tags.model_copy(update={"aliases": ["1"]})
    policy.spec.imports[0] = imp.model_copy(update={"tags": tags})
    return policy


def test_the_tag_is_written_after_the_sbom_the_attestations_and_the_signature() -> None:
    registry = _busybox_registry()

    class _Witness(FakeAttestor):
        def sign(self, subject_ref: str) -> None:
            assert registry.artifact_referrers and self.attested
            assert registry.published == []
            super().sign(subject_ref)

    attestor = _Witness()
    report = _run_gated(
        _admitted(_copy_policy()),
        registry,
        attestor=attestor,
        sbom_generator=FakeSbomGenerator(),
        sbom_formats=["spdx-json"],
    )
    assert _only_op(report).error is None
    [stamped] = registry.stamped
    assert attestor.signed == [stamped]
    assert registry.copied[-1] == (stamped, f"{_BUSYBOX}:1.36.0")


@pytest.mark.parametrize("admit", [True, False], ids=["admitted", "placed"])
@pytest.mark.parametrize("failing", ["sbom", "attestation"])
def test_an_incomplete_image_gets_no_tag_and_no_alias(admit: bool, failing: str) -> None:
    policy = _with_alias(_copy_policy())
    registry = _busybox_registry()
    attestor = _AttestFails() if failing == "attestation" else FakeAttestor()
    run = _run_gated if admit else _run
    report = run(
        _admitted(policy) if admit else policy,
        registry,
        attestor=attestor,
        sbom_generator=FakeSbomGenerator(fail=failing == "sbom"),
        sbom_formats=["spdx-json"],
    )
    op = _only_op(report)  # the failed import, and no alias operation
    assert op.kind == "imported" and op.error is not None
    assert attestor.signed == []
    assert registry.published == [] and registry.deleted == []


def test_an_import_whose_signature_fails_gets_no_tag_and_no_alias() -> None:
    registry = _busybox_registry()
    report = _run_gated(_admitted(_with_alias(_copy_policy())), registry, attestor=_SignFails())
    op = _only_op(report)
    assert op.error is not None and op.error.type == "CosignError"
    assert registry.published == [] and registry.deleted == []


def test_an_update_whose_signature_fails_leaves_the_tag_alone() -> None:
    src = "docker.io/library/busybox"
    registry = FakeRegistryPort(
        tags={src: ["1.36.0"], _BUSYBOX: ["1.36.0"]},
        infos={
            f"{src}:1.36.0": ImageInfo(
                digest="sha256:new", created=NOW - timedelta(days=30), annotations={}
            ),
            f"{_BUSYBOX}:1.36.0": ImageInfo(
                digest="sha256:admitted",
                created=NOW - timedelta(days=30),
                annotations={"org.opencontainers.image.base.digest": "sha256:old"},
            ),
        },
    )
    op = _only_op(_run_gated(_admitted(_copy_policy()), registry, attestor=_SignFails()))
    assert op.kind == "updated" and op.error is not None
    assert registry.published == [] and registry.deleted == []


def test_a_run_killed_before_the_signature_leaves_no_tag() -> None:
    # No handler runs on a kill: only the order of the writes protects the tag.
    class _Killed(FakeAttestor):
        def sign(self, subject_ref: str) -> None:
            raise KeyboardInterrupt

    registry = _busybox_registry()
    with pytest.raises(KeyboardInterrupt):
        _run_gated(_admitted(_copy_policy()), registry, attestor=_Killed())
    assert registry.published == []


def test_a_signed_image_whose_tag_cannot_be_written_fails() -> None:
    registry = _busybox_registry(fail_copy={f"{_BUSYBOX}:1.36.0"})
    attestor = FakeAttestor()
    op = _only_op(_run_gated(_admitted(_copy_policy()), registry, attestor=attestor))
    assert op.error is not None and op.applied is False
    assert attestor.signed == registry.stamped


@pytest.mark.parametrize("step", ["fail_copy", "fail_annotate"])
def test_a_failed_landing_or_stamp_writes_no_tag(step: str) -> None:
    registry = _busybox_registry(**{step: {f"{_BUSYBOX}@sha256:s"}})
    op = _only_op(_run_gated(_admitted(_copy_policy()), registry, attestor=FakeAttestor()))
    assert op.error is not None
    assert registry.published == [] and registry.deleted == []


def test_admitted_backfill_attests_without_signing() -> None:
    # A kept digest was not judged this round: no verdict, so no signature.
    attestor = FakeAttestor()
    _run_gated(_admitted(_copy_policy()), _busybox_registry(["1.36.0"]), attestor=attestor)
    assert [ref for ref, _s in attestor.attested] == ["reg.local/demo/busybox@sha256:mirrordigest"]
    assert attestor.signed == []


def test_admit_without_signer_is_refused_before_placing() -> None:
    registry = _busybox_registry()
    with pytest.raises(ConfigError, match="KNOCK_ATTEST_SIGNER"):
        _run(_admitted(_copy_policy()), registry, attestor=None)
    assert registry.copied == []


@pytest.mark.parametrize("dry_run", [False, True])
def test_admit_without_the_gate_is_refused_before_placing(dry_run: bool) -> None:
    # Nobody judged these images: signing them would say the opposite (ADR 0072).
    registry, attestor = _busybox_registry(), FakeAttestor()
    with pytest.raises(ConfigError, match="--apply-plan"):
        _run(_admitted(_copy_policy()), registry, attestor=attestor, dry_run_tags=dry_run)
    assert registry.copied == []
    assert attestor.attested == [] and attestor.signed == []


def test_revoking_admit_removes_no_signature() -> None:
    # A previously admitted, signed (and attested) digest reconciled with admit: false.
    bundle = Referrer(
        digest="sha256:bundle",
        artifact_type=COSIGN_ATTESTATION_ARTIFACT_TYPE,
        annotations={},
        subject_tag="1.36.0",
    )
    registry = _busybox_registry(["1.36.0"], referrers={"reg.local/demo/busybox:1.36.0": [bundle]})
    attestor = FakeAttestor()
    _run(_copy_policy(), registry, attestor=attestor)
    assert registry.deleted == []
    assert registry.unmarked == []
    assert attestor.signed == []
