"""The gate between reconcile's diff and its application (--plan-out / --apply-plan)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from knock.adapters.local_archiver import LocalArchiver
from knock.config import CACertSource, PackageMirror, RegistryConfig
from knock.domain.admission_report import REPORT_PREDICATE_TYPE
from knock.domain.gate import Gate, PlannedOperation, ReconcilePlan
from knock.domain.mirror_policy import MirrorPolicy, parse_mirror_policy
from knock.domain.placement_exception import SCAI_PREDICATE_TYPE
from knock.domain.verdict import VSA_PREDICATE_TYPE
from knock.errors import ConfigError, CosignError
from knock.ports.attestor import AttestationRef
from knock.ports.registry import ImageInfo
from knock.use_cases.reconcile_registry import Staging
from knock.use_cases.report import Operation, RunReport
from tests.fakes.attestor import FakeAttestor
from tests.fakes.image_builder import FakeImageBuilder
from tests.fakes.registry import FakeRegistryPort
from tests.fakes.reporter import FakeReporter
from tests.fakes.sbom_generator import FakeSbomGenerator
from tests.fakes.source import FakeSourcePort

NOW = datetime(2026, 6, 11, tzinfo=UTC)
OLD = NOW - timedelta(days=30)  # past the 7-day stability window
SRC = "docker.io/library/busybox"
DEST = "reg.local/demo/busybox"
BASE = "org.opencontainers.image.base.digest"

POLICY = """
apiVersion: knock.io/v1alpha1
kind: MirrorPolicy
metadata: { name: busybox }
spec:
  artifactType: image
  admit: {admit}
  source: { registry: docker.io, repository: library/busybox }
  imports:
    - name: stable
      tags: { includeRegex: "^1\\\\.3[67]\\\\.0$", aliases: ["1"] }
      destinations: [{ project: demo, repository: busybox }]
"""


def _policy(admit: bool = False) -> MirrorPolicy:
    return parse_mirror_policy(POLICY.replace("{admit}", str(admit).lower()))


def _registry(mirror: dict[str, str] | None = None) -> FakeRegistryPort:
    """Source tags 1.36.0 (sha256:s36) and 1.37.0 (sha256:s37); `mirror` maps a placed
    destination tag to the source digest recorded in its stamp."""
    mirror = mirror or {}
    infos = {
        f"{SRC}:1.36.0": ImageInfo(digest="sha256:s36", created=OLD, annotations={}),
        f"{SRC}:1.37.0": ImageInfo(digest="sha256:s37", created=OLD, annotations={}),
    }
    for tag, base in mirror.items():
        infos[f"{DEST}:{tag}"] = ImageInfo(
            digest=f"sha256:placed-{tag}", created=OLD, annotations={BASE: base}
        )
    return FakeRegistryPort(tags={SRC: ["1.36.0", "1.37.0"], DEST: list(mirror)}, infos=infos)


def _run(policy: MirrorPolicy, registry: FakeRegistryPort, gate: Gate, **over: object) -> RunReport:
    from knock.use_cases.reconcile import reconcile_policies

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
        gate=gate,
    )
    kwargs.update(over)
    return reconcile_policies([policy], **kwargs)  # type: ignore[arg-type]


def _entry(tag: str, digest: str, kind: str = "import") -> PlannedOperation:
    return PlannedOperation.model_validate(
        dict(
            policy="busybox",
            kind=kind,
            destination=DEST,
            tag=tag,
            source=SRC,
            sourceTag=tag,
            sourceDigest=digest,
        )
    )


def _report(digest: str, conclusion: str | None = "accepted") -> dict:
    """A regis report that judged `digest` (only what knock reads)."""
    playbook = {"playbook_name": "standard", "ruleset_hash": "sha256:" + "f" * 64}
    return {
        "schemaVersion": 9,
        "request": {"tag": digest, "digest": digest},
        "playbooks": [playbook | ({"conclusion": conclusion} if conclusion else {})],
        "results": {},
    }


def _approve(*entries: PlannedOperation, judged: bool = True) -> Gate:
    """The approved plan, each entry handed the report it was judged on unless not `judged`."""
    reports = {e.key(): _report(e.source_digest) for e in entries} if judged else {}
    return Gate.from_plan(ReconcilePlan(operations=list(entries)), reports)


def _ops(report: RunReport) -> list[Operation]:
    return [op for v in report.policies[0].targets[0].variants for op in v.operations]


def test_plan_out_records_every_import_and_places_nothing() -> None:
    registry, gate = _registry(), Gate()
    _run(_policy(), registry, gate, dry_run_tags=True, dry_run_deletions=True)
    assert gate.planned == [_entry("1.36.0", "sha256:s36"), _entry("1.37.0", "sha256:s37")]
    assert registry.copied == [] and registry.annotated == []


def test_plan_out_marks_a_transform_change_as_rebuild() -> None:
    policy = parse_mirror_policy(Path("docs/examples/hardened/redis.yml").read_text())
    src, dest = "docker.io/library/redis", "reg.local/hardened/redis"
    registry = FakeRegistryPort(
        tags={src: ["7.2.5"], dest: ["7.2.5"]},
        infos={
            f"{src}:7.2.5": ImageInfo(digest="sha256:same", created=OLD, annotations={}),
            # upstream unchanged; the recorded transform version is not the policy's
            f"{dest}:7.2.5": ImageInfo(
                digest="sha256:p5",
                created=OLD,
                annotations={BASE: "sha256:same", "io.knock.transform.version": "stale"},
            ),
        },
    )
    gate = Gate()
    _run(policy, registry, gate, dry_run_tags=True, dry_run_deletions=True)
    assert [(op.tag, op.kind, op.source_digest) for op in gate.planned] == [
        ("7.2.5", "rebuild", "sha256:same")
    ]
    assert [op.transformed for op in gate.planned] == [True]  # the policy declares a transform


def test_plan_out_says_a_copy_is_not_transformed() -> None:
    gate = Gate()
    _run(_policy(), _registry(), gate, dry_run_tags=True, dry_run_deletions=True)
    assert [op.transformed for op in gate.planned] == [False, False]


def test_plan_out_marks_a_settled_upstream_move_as_update() -> None:
    gate = Gate()
    registry = _registry({"1.36.0": "sha256:old", "1.37.0": "sha256:s37"})
    _run(_policy(), registry, gate, dry_run_tags=True, dry_run_deletions=True)
    assert gate.planned == [_entry("1.36.0", "sha256:s36", "update")]


def test_apply_plan_places_only_approved_operations() -> None:
    registry = _registry()
    report = _run(_policy(), registry, _approve(_entry("1.36.0", "sha256:s36")))
    assert registry.copied[0] == (f"{SRC}@sha256:s36", f"{DEST}@sha256:s36")
    assert not any(dst == f"{DEST}@sha256:s37" for _src, dst in registry.copied)
    kinds = {op.out_tag: op.kind for op in _ops(report)}
    assert kinds["1.36.0"] == "imported"
    assert kinds["1.37.0"] == "withheld"
    assert report.totals.withheld == 1
    assert report.status == "ok"  # a refusal is a verdict, not a failure


def test_refused_import_does_not_move_the_alias() -> None:
    registry = _registry()
    _run(_policy(), registry, _approve(_entry("1.36.0", "sha256:s36")))
    # alias "1" targets the highest tag, 1.37.0, which was withheld: never written.
    assert not any(dst == f"{DEST}:1" for _src, dst in registry.copied)


def test_upstream_moved_since_the_plan_withholds() -> None:
    registry = _registry()
    report = _run(_policy(), registry, _approve(_entry("1.36.0", "sha256:evaluated-earlier")))
    assert registry.copied == []
    assert {op.kind for op in _ops(report)} == {"withheld"}


def test_refused_update_keeps_the_version_in_service() -> None:
    registry = _registry({"1.36.0": "sha256:old", "1.37.0": "sha256:s37"})
    report = _run(_policy(), registry, _approve())
    assert not any(dst == f"{DEST}:1.36.0" for _src, dst in registry.copied)
    assert registry.deleted == []
    kinds = {op.out_tag: op.kind for op in _ops(report)}
    assert kinds["1.36.0"] == "withheld"
    assert kinds["1.37.0"] == "skipped"


def test_admitted_policy_signs_only_approved_placements() -> None:
    attestor = FakeAttestor()
    _run(
        _policy(admit=True),
        _registry(),
        _approve(_entry("1.36.0", "sha256:s36")),
        attestor=attestor,
    )
    assert len(attestor.signed) == 1
    assert attestor.signed[0] == attestor.attested[0][0]
    # the report the admission was judged on, then its verdict, last before the signature
    (subject, statement), (vsa_subject, vsa) = attestor.attested[-2:]
    assert subject == vsa_subject == attestor.signed[0]
    assert statement["predicateType"] == REPORT_PREDICATE_TYPE
    assert statement["predicate"] == _report("sha256:s36")
    assert vsa["predicateType"] == VSA_PREDICATE_TYPE
    assert vsa["predicate"]["resourceUri"] == f"oci://{subject}"
    assert vsa["predicate"]["policy"]["digest"] == {"sha256": "f" * 64}
    assert vsa["predicate"]["inputAttestations"][0]["name"] == REPORT_PREDICATE_TYPE


def test_an_admission_without_its_report_is_withheld() -> None:
    attestor, registry = FakeAttestor(), _registry()
    report = _run(
        _policy(admit=True),
        registry,
        _approve(_entry("1.36.0", "sha256:s36"), judged=False),
        attestor=attestor,
    )
    [op] = [o for o in _ops(report) if o.out_tag == "1.36.0"]
    assert (op.kind, op.reason) == ("withheld", "report-missing")
    assert registry.copied == [] and attestor.signed == []


def test_an_admission_judged_on_another_digest_is_withheld() -> None:
    entry = _entry("1.36.0", "sha256:s36")
    gate = Gate.from_plan(ReconcilePlan(operations=[entry]), {entry.key(): _report("sha256:x")})
    attestor = FakeAttestor()
    report = _run(_policy(admit=True), _registry(), gate, attestor=attestor)
    [op] = [o for o in _ops(report) if o.out_tag == "1.36.0"]
    assert (op.kind, op.reason) == ("withheld", "report-mismatch")
    assert attestor.signed == []


def test_an_image_whose_report_is_dated_in_the_future_is_withheld() -> None:
    entry = _entry("1.36.0", "sha256:s36")
    dated = _report("sha256:s36")
    dated["request"]["timestamp"] = (NOW + timedelta(hours=1)).isoformat()
    gate = Gate.from_plan(ReconcilePlan(operations=[entry]), {entry.key(): dated})
    attestor, registry = FakeAttestor(), _registry()
    report = _run(_policy(admit=True), registry, gate, attestor=attestor)
    [op] = [o for o in _ops(report) if o.out_tag == "1.36.0"]
    assert (op.kind, op.reason) == ("withheld", "report-future-dated")
    assert registry.copied == [] and attestor.attested == [] and attestor.signed == []


@pytest.mark.parametrize("conclusion", ["refused", "inconclusive", None])
def test_an_image_its_report_does_not_accept_is_withheld(conclusion: str | None) -> None:
    entry = _entry("1.36.0", "sha256:s36")
    judged = {entry.key(): _report("sha256:s36", conclusion)}
    gate = Gate.from_plan(ReconcilePlan(operations=[entry]), judged)
    attestor, registry = FakeAttestor(), _registry()
    report = _run(_policy(admit=True), registry, gate, attestor=attestor)
    [op] = [o for o in _ops(report) if o.out_tag == "1.36.0"]
    assert (op.kind, op.reason) == ("withheld", "conclusion-mismatch")
    assert registry.copied == [] and attestor.attested == [] and attestor.signed == []


def test_a_policy_that_does_not_admit_needs_no_report() -> None:
    attestor = FakeAttestor()
    _run(
        _policy(),
        _registry(),
        _approve(_entry("1.36.0", "sha256:s36"), judged=False),
        attestor=attestor,
    )
    assert attestor.attested and attestor.signed == []
    assert all(s["predicateType"] != REPORT_PREDICATE_TYPE for _r, s in attestor.attested)


def test_backfill_under_the_gate_attests_without_signing() -> None:
    # Placed and current, but unattested: the backfill runs; this round judged nothing.
    attestor = FakeAttestor()
    registry = _registry({"1.36.0": "sha256:s36", "1.37.0": "sha256:s37"})
    _run(_policy(admit=True), registry, _approve(), attestor=attestor)
    assert len(attestor.attested) == 2
    assert attestor.signed == []


TAKEN = {"by": "jane.doe", "why": "fix due next week", "at": "2026-06-10T09:00:00Z"}


def _excepted(tag: str = "1.36.0", digest: str = "sha256:s36") -> Gate:
    op = PlannedOperation.model_validate(
        _entry(tag, digest).model_dump(by_alias=True, exclude_none=True) | {"exception": TAKEN}
    )
    return Gate.from_plan(ReconcilePlan(operations=[op]))


def test_an_exception_places_an_admitting_policys_image_without_admitting_it() -> None:
    attestor, registry = FakeAttestor(), _registry()
    report = _run(
        _policy(admit=True),
        registry,
        _excepted(),
        attestor=attestor,
        sbom_generator=FakeSbomGenerator(),
        sbom_formats=["spdx-json"],
    )
    [op] = [o for o in _ops(report) if o.out_tag == "1.36.0"]
    assert (op.kind, op.applied, op.reason) == ("imported", True, None)
    placed = f"{DEST}@{op.out_digest}"
    assert registry.copied[-1] == (placed, f"{DEST}:1.36.0")
    assert registry.annotated  # stamped
    assert registry.artifact_referrers  # SBOM attached
    assert attestor.attested[-1][0] == placed
    exception = attestor.attested[-1][1]
    assert exception["predicateType"] == SCAI_PREDICATE_TYPE
    assert exception["predicate"]["attributes"] == [
        {"attribute": "PLACED_BY_EXCEPTION", "conditions": TAKEN}
    ]
    # neither signed nor judged
    assert attestor.signed == []
    types = {s["predicateType"] for _r, s in attestor.attested}
    assert not types & {VSA_PREDICATE_TYPE, REPORT_PREDICATE_TYPE}


def test_an_exception_holds_for_its_digest_only() -> None:
    registry = _registry()
    report = _run(
        _policy(admit=True),
        registry,
        _excepted(digest="sha256:earlier"),
        attestor=FakeAttestor(),
    )
    assert registry.copied == []
    assert {op.kind for op in _ops(report)} == {"withheld"}


def test_an_exception_on_an_ordinary_policy_is_attested_too() -> None:
    attestor = FakeAttestor()
    _run(_policy(), _registry(), _excepted(), attestor=attestor)
    assert attestor.attested[-1][1]["predicateType"] == SCAI_PREDICATE_TYPE


def test_an_exception_without_a_signer_is_refused_before_anything_is_placed() -> None:
    registry = _registry()
    with pytest.raises(ConfigError, match="KNOCK_ATTEST_SIGNER"):
        _run(_policy(), registry, _excepted())
    assert registry.copied == []


def test_an_exception_that_cannot_be_attested_leaves_no_tag() -> None:
    class _NoException(FakeAttestor):
        def attest(self, subject_ref: str, statement: dict[str, Any]) -> AttestationRef:
            if statement["predicateType"] == SCAI_PREDICATE_TYPE:
                raise CosignError("down")
            return super().attest(subject_ref, statement)

    registry = _registry()
    report = _run(_policy(admit=True), registry, _excepted(), attestor=_NoException())
    assert report.totals.failed == 1
    assert not any(dst == f"{DEST}:1.36.0" for _src, dst in registry.copied)


def test_an_exception_on_an_image_held_in_staging_is_withheld() -> None:
    # The exception names the source digest; the image to place would be another one.
    policy = parse_mirror_policy(
        POLICY.replace("{admit}", "true").replace(
            "      destinations",
            "      transform: [ { setUser: { user: '1000:1000' } } ]\n"
            "      probe: { command: [busybox] }\n      destinations",
        )
    )
    attestor, builder = FakeAttestor(), FakeImageBuilder()
    staging = Staging(config=RegistryConfig(host="stage.local"))
    report = _run(
        policy, _registry(), _excepted(), attestor=attestor, builder=builder, staging=staging
    )
    [op] = [o for o in _ops(report) if o.out_tag == "1.36.0"]
    assert (op.kind, op.reason) == ("withheld", "exception-staged")
    assert staging.entries == [] and builder.requests == [] and attestor.attested == []
