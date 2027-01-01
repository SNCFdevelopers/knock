"""knock signs a policy's declarations for regis, on placement and again when they change."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from knock.adapters.local_archiver import LocalArchiver
from knock.config import RegistryConfig
from knock.domain.admission_report import REPORT_PREDICATE_TYPE
from knock.domain.attestation import COSIGN_ATTESTATION_ARTIFACT_TYPE, DEPENDENCY_PREDICATE_TYPE
from knock.domain.declarations import BUNDLE_PREDICATE_TYPE_KEY, DECLARATIONS_PREDICATE_TYPE
from knock.domain.mirror_policy import MirrorPolicy, parse_mirror_policy
from knock.domain.verdict import VSA_PREDICATE_TYPE
from knock.errors import ConfigError
from knock.ports.registry import ImageInfo, Referrer
from knock.use_cases.reconcile import reconcile_policies
from knock.use_cases.report import Operation, RunReport
from tests.fakes.attestor import FakeAttestor
from tests.fakes.gate import approve_all
from tests.fakes.image_builder import FakeImageBuilder
from tests.fakes.registry import FakeRegistryPort
from tests.fakes.reporter import FakeReporter
from tests.fakes.source import FakeSourcePort

NOW = datetime(2026, 12, 18, tzinfo=UTC)
SRC = "docker.io/library/node"
DEST = "reg.local/lib/node"
PLACED = "sha256:placed"
NODE = {"endoflife": {"product": "nodejs"}}


def _policy(
    analyzers: dict[str, dict[str, str]] | None = NODE, *, admit: bool = False
) -> MirrorPolicy:
    declarations = "" if analyzers is None else f"  declarations: {{ analyzers: {analyzers} }}\n"
    return parse_mirror_policy(
        "apiVersion: knock.io/v1alpha1\n"
        "kind: MirrorPolicy\n"
        "metadata: { name: node }\n"
        "spec:\n"
        "  artifactType: image\n"
        f"  admit: {str(admit).lower()}\n"
        "  source: { registry: docker.io, repository: library/node }\n"
        + declarations
        + "  imports:\n"
        "    - name: lts\n"
        '      tags: { includeRegex: "^22$" }\n'
        "      destinations: [{ project: lib, repository: node }]\n"
    )


def _bundle(predicate_type: str | None) -> Referrer:
    return Referrer(
        digest=f"sha256:bundle-{predicate_type}",
        artifact_type=COSIGN_ATTESTATION_ARTIFACT_TYPE,
        annotations={BUNDLE_PREDICATE_TYPE_KEY: predicate_type} if predicate_type else {},
        subject_tag="22",
    )


def _registry(*, placed: bool, referrers: list[Referrer] | None = None) -> FakeRegistryPort:
    infos = {f"{SRC}:22": ImageInfo(digest="sha256:src", created=NOW, annotations={})}
    if placed:
        infos[f"{DEST}:22"] = ImageInfo(
            digest=PLACED,
            created=NOW,
            annotations={"org.opencontainers.image.base.digest": "sha256:src"},
        )
    return FakeRegistryPort(
        tags={SRC: ["22"], DEST: ["22"] if placed else []},
        infos=infos,
        referrers={f"{DEST}:22": referrers or []} if placed else None,
    )


def _run(policy: MirrorPolicy, registry: FakeRegistryPort, **over: object) -> RunReport:
    kwargs: dict[str, object] = dict(
        registry=registry,
        builder=FakeImageBuilder(),
        source=FakeSourcePort(),
        archiver=LocalArchiver(),
        roster={"local": RegistryConfig(host="reg.local")},
        ca_certs={},
        package_mirrors={},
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


def _ops(report: RunReport) -> list[Operation]:
    return [op for v in report.policies[0].targets[0].variants for op in v.operations]


def _declared(attestor: FakeAttestor) -> list[tuple[str, dict[str, Any]]]:
    return [
        (ref, s["predicate"])
        for ref, s in attestor.attested
        if s["predicateType"] == DECLARATIONS_PREDICATE_TYPE
    ]


def _earlier(analyzers: dict[str, dict[str, str]]) -> dict[str, list[dict[str, Any]]]:
    return {
        f"{DEST}@{PLACED}": [
            {
                "predicateType": DECLARATIONS_PREDICATE_TYPE,
                "predicate": {"analyzers": analyzers, "attested_at": "2026-12-01T00:00:00+00:00"},
            }
        ]
    }


def test_a_placed_image_carries_the_declarations_and_no_regis_annotation() -> None:
    registry = _registry(placed=False)
    attestor = FakeAttestor()
    _run_gated(_policy(admit=True), registry, attestor=attestor)
    [(subject, predicate)] = _declared(attestor)
    assert predicate == {"analyzers": NODE, "attested_at": NOW.isoformat()}
    assert subject.startswith(f"{DEST}@sha256:")
    # signed after every attestation: admission is the last act
    assert [s["predicateType"] for _r, s in attestor.attested] == [
        DEPENDENCY_PREDICATE_TYPE,
        DECLARATIONS_PREDICATE_TYPE,
        REPORT_PREDICATE_TYPE,
        VSA_PREDICATE_TYPE,
    ]
    assert attestor.signed == [subject]
    [(_ref, stamp)] = registry.annotated
    assert not any(k.startswith("io.regis") for k in stamp)


def test_a_policy_without_declarations_attests_none() -> None:
    attestor = FakeAttestor()
    _run(_policy(None), _registry(placed=False), attestor=attestor)
    assert _declared(attestor) == []


def test_a_backfilled_digest_gets_its_declarations_too() -> None:
    attestor = FakeAttestor()
    _run(_policy(), _registry(placed=True), attestor=attestor)
    assert [ref for ref, _p in _declared(attestor)] == [f"{DEST}@{PLACED}"]


def test_unchanged_declarations_attest_nothing() -> None:
    registry = _registry(
        placed=True,
        referrers=[_bundle(DEPENDENCY_PREDICATE_TYPE), _bundle(DECLARATIONS_PREDICATE_TYPE)],
    )
    attestor = FakeAttestor(statements=_earlier(NODE))
    report = _run(_policy(), registry, attestor=attestor)
    assert attestor.attested == []
    assert [op.kind for op in _ops(report)] == ["skipped"]


def test_changed_declarations_are_attested_again_without_placing() -> None:
    registry = _registry(
        placed=True,
        referrers=[_bundle(DEPENDENCY_PREDICATE_TYPE), _bundle(DECLARATIONS_PREDICATE_TYPE)],
    )
    attestor = FakeAttestor(statements=_earlier({"endoflife": {"product": "node"}}))
    report = _run_gated(_policy(admit=True), registry, attestor=attestor)
    assert _declared(attestor) == [
        (f"{DEST}@{PLACED}", {"analyzers": NODE, "attested_at": NOW.isoformat()})
    ]
    assert registry.copied == [] and registry.annotated == []
    assert attestor.signed == []  # a kept digest is not admitted again
    [op] = _ops(report)
    assert (op.kind, op.reason, op.applied, op.out_digest) == (
        "attested",
        "declarations-changed",
        True,
        PLACED,
    )


def test_removed_declarations_are_retracted() -> None:
    registry = _registry(
        placed=True,
        referrers=[_bundle(DEPENDENCY_PREDICATE_TYPE), _bundle(DECLARATIONS_PREDICATE_TYPE)],
    )
    attestor = FakeAttestor(statements=_earlier(NODE))
    _run(_policy(None), registry, attestor=attestor)
    assert [p["analyzers"] for _r, p in _declared(attestor)] == [{}]


def test_new_declarations_skip_the_read_back_when_no_referrer_holds_any() -> None:
    attestor = FakeAttestor()
    _run(
        _policy(),
        _registry(placed=True, referrers=[_bundle(DEPENDENCY_PREDICATE_TYPE)]),
        attestor=attestor,
    )
    assert attestor.predicates_read == []
    assert len(_declared(attestor)) == 1


def test_no_declarations_and_none_attested_read_nothing() -> None:
    attestor = FakeAttestor()
    _run(
        _policy(None),
        _registry(placed=True, referrers=[_bundle(DEPENDENCY_PREDICATE_TYPE)]),
        attestor=attestor,
    )
    assert attestor.predicates_read == [] and attestor.attested == []


def test_a_dry_run_reports_the_change_and_attests_nothing() -> None:
    registry = _registry(placed=True, referrers=[_bundle(DEPENDENCY_PREDICATE_TYPE)])
    attestor = FakeAttestor()
    report = _run(_policy(), registry, attestor=attestor, dry_run_tags=True)
    assert attestor.attested == []
    [op] = _ops(report)
    assert (op.kind, op.applied, op.out_digest) == ("attested", False, None)


def test_a_failed_read_back_fails_the_operation() -> None:
    registry = _registry(
        placed=True,
        referrers=[_bundle(DEPENDENCY_PREDICATE_TYPE), _bundle(DECLARATIONS_PREDICATE_TYPE)],
    )
    report = _run(_policy(), registry, attestor=FakeAttestor(fail=True))
    [op] = _ops(report)
    assert op.kind == "attested" and op.error is not None
    assert report.totals.failed == 1


def test_declarations_without_a_signer_are_refused_up_front() -> None:
    registry = _registry(placed=False)
    with pytest.raises(ConfigError, match="declarations"):
        _run(_policy(), registry, attestor=None)
    assert registry.copied == []


def test_without_an_attestor_nothing_is_read() -> None:
    report = _run(_policy(None), _registry(placed=True), attestor=None)
    assert [op.kind for op in _ops(report)] == ["skipped"]
