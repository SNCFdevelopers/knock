"""One span per plan, placement and rebuild. Its status tells the tool's health, never a verdict."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from knock.domain.gate import Gate
from knock.domain.mirror_policy import parse_mirror_policy
from knock.errors import RegctlError, SourceError
from knock.ports.registry import ImageInfo
from knock.use_cases.report import RunReport, run_failure
from tests.fakes.attestor import FakeAttestor
from tests.fakes.registry import FakeRegistryPort
from tests.fakes.source import FakeSourcePort
from tests.fakes.tracer import FakeSpan, FakeTracer
from tests.unit.use_cases import test_promote as promote
from tests.unit.use_cases import test_reconcile_gate as gated
from tests.unit.use_cases import test_reconcile_git as git
from tests.unit.use_cases import test_reconcile_staging as staging

S36 = gated._entry("1.36.0", "sha256:s36")
S37 = gated._entry("1.37.0", "sha256:s37")


def _reconcile(
    registry: FakeRegistryPort, gate: Gate | None, *, admit: bool = False, **over: object
) -> tuple[FakeTracer, RunReport]:
    tracer = FakeTracer()
    policy = over.pop("policy", None) or gated._policy(admit)
    report = gated._run(policy, registry, gate, tracer=tracer, **over)  # type: ignore[arg-type]
    return tracer, report


def _span(name: str, tag: str | None, **over: object) -> FakeSpan:
    base = FakeSpan(
        name=name,
        policy="busybox",
        image=gated.SRC,
        digest=f"sha256:s{tag[2:4]}" if tag else None,
        tag=tag,
        destination=gated.DEST,
    )
    return replace(base, **over)  # type: ignore[arg-type]


def test_each_image_is_planned_then_placed() -> None:
    tracer, report = _reconcile(gated._registry(), None)
    placed = f"{gated.DEST}:"
    assert tracer.spans == [
        _span("knock plan", "1.36.0"),
        _span("knock plan", "1.37.0"),
        _span("knock place", "1.36.0", destination=placed + "1.36.0", outcome="imported"),
        _span("knock place", "1.37.0", destination=placed + "1.37.0", outcome="imported"),
    ]
    assert run_failure(report) is None


def test_a_plan_places_nothing_and_says_nothing_of_a_placement() -> None:
    tracer, _ = _reconcile(gated._registry(), Gate(), dry_run_tags=True, dry_run_deletions=True)
    assert [s.name for s in tracer.spans] == ["knock plan", "knock plan"]


def test_an_image_withheld_for_want_of_an_accepted_verdict_is_no_failure() -> None:
    plan = gated._approve(S36, judged=False)
    tracer, report = _reconcile(gated._registry(), plan, admit=True, attestor=FakeAttestor())
    missing, refused = tracer.named("knock place")
    assert (missing.outcome, missing.reason, missing.error) == ("withheld", "report-missing", None)
    # 1.37.0 left the plan: its evaluator refused it, and the plan does not say why.
    assert (refused.outcome, refused.reason, refused.error) == ("withheld", None, None)
    assert run_failure(report) is None


def test_a_copy_the_registry_refuses_is_a_failure() -> None:
    registry = gated._registry()
    registry._fail_copy = {f"{gated.DEST}@sha256:s36"}
    tracer, report = _reconcile(registry, None)
    failed, placed = tracer.named("knock place")
    assert (failed.error, failed.outcome) == ("RegctlError", None)
    assert (placed.error, placed.outcome) == (None, "imported")
    assert run_failure(report) == "RegctlError"


def test_an_image_its_source_does_not_serve_is_a_failed_plan() -> None:
    registry = gated._registry()
    registry._fail_inspect = {f"{gated.SRC}:1.36.0"}
    tracer, report = _reconcile(registry, None)
    assert tracer.spans == [_span("knock plan", "1.36.0", digest=None, error="RegctlError")]
    assert run_failure(report) == "RegctlError"


class _Unlistable(FakeRegistryPort):
    def __init__(self, repo: str) -> None:
        healthy = gated._registry()
        super().__init__(tags=healthy._tags, infos=healthy._infos)
        self._repo = repo

    def list_tags(self, repo_ref: str) -> list[str]:
        if repo_ref == self._repo:
            raise RegctlError("connection refused")
        return super().list_tags(repo_ref)


def test_a_source_that_cannot_be_listed_is_a_failed_plan() -> None:
    tracer = FakeTracer()
    with pytest.raises(RegctlError):
        gated._run(gated._policy(), _Unlistable(gated.SRC), None, tracer=tracer)  # type: ignore[arg-type]
    assert tracer.spans == [_span("knock plan", None, destination=None, error="RegctlError")]


def test_a_destination_that_cannot_be_listed_is_a_failed_plan() -> None:
    tracer, _ = _reconcile(_Unlistable(gated.DEST), None)
    assert tracer.spans[-1] == _span("knock plan", None, error="RegctlError")


def test_a_transformed_image_is_rebuilt() -> None:
    policy = parse_mirror_policy(Path("docs/examples/hardened/redis.yml").read_text())
    src = "docker.io/library/redis"
    infos = {f"{src}:7.2.5": ImageInfo(digest="sha256:up", created=gated.OLD, annotations={})}
    registry = FakeRegistryPort(tags={src: ["7.2.5"]}, infos=infos)
    tracer, _ = _reconcile(registry, None, policy=policy, attestor=FakeAttestor())
    [span] = tracer.named("knock rebuild")
    assert (span.digest, span.outcome) == ("sha256:up", "imported")
    assert tracer.named("knock place") == []


def test_a_repaired_image_is_rebuilt_into_staging() -> None:
    tracer = FakeTracer()
    policy, registry = staging._policy(transform=False), staging._registry()
    held = staging._staging()
    plan = staging._approved(policy, registry)
    staging._run(policy, registry, gate=plan, staging=held, tracer=tracer)
    span, _other = tracer.named("knock rebuild")
    assert span.outcome == "staged"
    assert span.destination is not None and span.destination.startswith("stage.local/")


def test_a_platform_the_source_lacks_is_a_failed_rebuild() -> None:
    policy = parse_mirror_policy(
        gated.POLICY.replace("{admit}", "false").replace(
            "      destinations:",
            "      platforms: [linux/amd64, linux/arm64]\n"
            "      transform: [ { setTimezone: { zone: UTC } } ]\n      destinations:",
        )
    )
    registry = gated._registry()
    for ref, info in registry._infos.items():
        registry._infos[ref] = replace(info, platforms=("linux/amd64",))
    tracer, _ = _reconcile(registry, None, policy=policy)
    assert {s.error for s in tracer.named("knock rebuild")} == {"PlatformUnavailableError"}


def test_a_promotion_is_a_placement_of_the_staged_digest() -> None:
    tracer = FakeTracer()
    promote._promote(promote._registry(), promote._entry(), tracer=tracer)
    assert tracer.spans == [
        FakeSpan(
            name="knock place",
            policy="busybox",
            image=promote.STAGED,
            digest=promote._digest("1.37.0"),
            tag="1.37.0",
            destination=f"{promote.DEST}:1.37.0",
            outcome="imported",
        )
    ]


def test_a_promotion_refused_for_want_of_a_verdict_is_no_failure() -> None:
    tracer = FakeTracer()
    report = promote._promote(
        promote._registry(), promote._entry(), policy=promote._policy(admit=True), tracer=tracer
    )
    [span] = tracer.spans
    assert (span.outcome, span.reason, span.error) == ("withheld", "report-missing", None)
    assert run_failure(report) is None


def test_a_promotion_that_lost_its_evidence_is_a_failure() -> None:
    tracer = FakeTracer()
    registry = promote._registry(lose_referrers=True)
    report = promote._promote(registry, promote._entry(), tracer=tracer)
    assert [s.error for s in tracer.spans] == ["PromotionRefusedError"]
    assert run_failure(report) == "PromotionRefusedError"


def _git_planner(source: FakeSourcePort, tracer: FakeTracer, tmp_path: Path) -> git.GitPlanner:
    planner = git._planner(source, FakeRegistryPort(tags={git._DEST: []}), work_dir=tmp_path)
    planner.tracer = tracer
    return planner


def test_a_skill_is_planned_and_placed_and_its_git_url_is_not_told(tmp_path: Path) -> None:
    tracer = FakeTracer()
    source = FakeSourcePort(revisions={(git._URL, git._REF): git._REV}, tree=git._TREE)
    planner = _git_planner(source, tracer, tmp_path)
    planner.plan([parse_mirror_policy(git._SKILL)])
    planner.apply(reporter=git.FakeReporter(), executor=None)
    plan, place = tracer.spans
    assert plan == FakeSpan("knock plan", "example-skill", None, None, None, None)
    assert (place.name, place.image, place.outcome) == ("knock place", git._DEST, "imported")
    assert place.digest is not None and place.digest.startswith("sha256:")
    assert git._URL not in repr(tracer.spans)


def test_a_git_server_that_does_not_answer_is_a_failed_plan(tmp_path: Path) -> None:
    tracer = FakeTracer()
    with pytest.raises(SourceError):
        _git_planner(FakeSourcePort(), tracer, tmp_path).plan([parse_mirror_policy(git._SKILL)])
    assert [s.error for s in tracer.spans] == ["SourceError"]
