from __future__ import annotations

import json
import threading
import time

import pytest

from knock.config import RegistryConfig
from knock.domain.attestation import COSIGN_ATTESTATION_ARTIFACT_TYPE
from knock.domain.in_place import build_in_place_statement
from knock.domain.scan.refs import pin_to_digest
from knock.domain.sharding import owns
from knock.errors import ConfigError, RegctlError
from knock.ports.registry import Referrer
from knock.use_cases import audit as audit_module
from knock.use_cases.audit import (
    AuditShard,
    CoverageReport,
    audit_coverage,
    audit_exit_code,
    coverage_report_json_schema,
)
from tests.fakes.attestor import FakeAttestor
from tests.fakes.registry import FakeRegistryPort

_ROSTER = {"harbor": RegistryConfig(host="harbor.example")}
_HOST = "harbor.example"
_REPO = f"{_HOST}/lib/redis"


def _pinned(image_ref: str) -> str:
    """The digest ref FakeRegistryPort serves for a tag: what the audit probes."""
    digest, _annotations = FakeRegistryPort().get_annotations(image_ref)
    return pin_to_digest(image_ref, digest)


def _cosign_ref(subject: str) -> Referrer:
    return Referrer(
        digest="sha256:sig",
        artifact_type=COSIGN_ATTESTATION_ARTIFACT_TYPE,
        annotations={},
        subject_tag=subject,
    )


def _reg(**kw: object) -> FakeRegistryPort:
    return FakeRegistryPort(
        repositories={_HOST: ["lib/redis"]},
        tags={_REPO: ["7.1", "7.2"]},
        annotations={
            f"{_REPO}:7.1": {"io.knock.policy": "redis"},  # covered
            f"{_REPO}:7.2": {},  # uncovered
        },
        **kw,
    )


def test_reports_covered_and_uncovered() -> None:
    report = audit_coverage(
        registry=_reg(), roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[f"{_REPO}:7.1"].covered is True
    assert by[f"{_REPO}:7.1"].policy == "redis"
    assert by[f"{_REPO}:7.2"].covered is False
    assert by[f"{_REPO}:7.2"].policy is None
    assert report.counts.scanned == 2
    assert report.counts.covered == 1
    assert report.counts.uncovered == 1
    assert report.counts.errored == 0
    assert audit_exit_code(report, fail_on_uncovered=False) == 0
    assert audit_exit_code(report, fail_on_uncovered=True) == 1


def test_all_covered_passes_the_gate() -> None:
    reg = FakeRegistryPort(
        repositories={_HOST: ["lib/redis"]},
        tags={_REPO: ["7.1"]},
        annotations={f"{_REPO}:7.1": {"io.knock.policy": "redis"}},
    )
    report = audit_coverage(
        registry=reg, roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    assert report.counts.uncovered == 0
    assert audit_exit_code(report, fail_on_uncovered=True) == 0


def test_read_error_recorded_and_reddens_exit_without_blocking_siblings() -> None:
    reg = _reg(fail_get={f"{_REPO}:7.1"})
    report = audit_coverage(
        registry=reg, roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    errs = [o for o in report.outcomes if o.error is not None]
    assert [o.image_ref for o in errs] == [f"{_REPO}:7.1"]
    assert errs[0].error is not None and errs[0].error.type == "RegctlError"
    assert report.counts.errored == 1
    assert any(o.image_ref == f"{_REPO}:7.2" and not o.covered for o in report.outcomes)
    assert audit_exit_code(report, fail_on_uncovered=False) == 2  # AdapterError -> 2


def test_only_registry_restricts_to_one_host() -> None:
    report = audit_coverage(
        registry=_reg(), roster=_ROSTER, only_registry="harbor", label_prefix="io.knock"
    )
    assert report.registries == ["harbor.example"]


def test_unknown_only_registry_raises_config_error() -> None:
    with pytest.raises(ConfigError):
        audit_coverage(
            registry=_reg(), roster=_ROSTER, only_registry="nope", label_prefix="io.knock"
        )


def test_configure_and_login_once_per_host() -> None:
    reg = _reg()
    roster = {"harbor": RegistryConfig(host=_HOST, username="robot", password="s3cret")}
    audit_coverage(registry=reg, roster=roster, only_registry=None, label_prefix="io.knock")
    assert reg.configured == [(_HOST, True, None)]
    assert reg.logins == [(_HOST, "robot")]


def test_json_schema_is_stable_and_serializable() -> None:
    json.dumps(coverage_report_json_schema())


def test_check_signed_off_leaves_signed_none() -> None:
    report = audit_coverage(
        registry=_reg(), roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    assert all(o.signed is None for o in report.outcomes)
    assert report.counts.signed == 0
    assert report.counts.unsigned == 0


def test_check_signed_probes_only_covered_images() -> None:
    reg = _reg(referrers={_pinned(f"{_REPO}:7.1"): [_cosign_ref(f"{_REPO}:7.1")]})
    report = audit_coverage(
        registry=reg,
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        check_signed=True,
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[f"{_REPO}:7.1"].signed is True  # covered + has cosign referrer
    assert by[f"{_REPO}:7.2"].signed is None  # uncovered -> not probed
    assert report.counts.signed == 1
    assert report.counts.unsigned == 0


def test_check_signed_covered_without_referrer_is_unsigned() -> None:
    report = audit_coverage(
        registry=_reg(),  # no referrers seeded
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        check_signed=True,
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[f"{_REPO}:7.1"].signed is False
    assert report.counts.signed == 0
    assert report.counts.unsigned == 1


def test_fail_on_unsigned_gate() -> None:
    report = audit_coverage(
        registry=_reg(),  # 7.1 covered-but-unsigned, 7.2 uncovered
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        check_signed=True,
    )
    assert report.counts.unsigned == 1
    assert audit_exit_code(report, fail_on_uncovered=False, fail_on_unsigned=False) == 0
    assert audit_exit_code(report, fail_on_uncovered=False, fail_on_unsigned=True) == 1


def test_read_error_dominates_unsigned_gate() -> None:
    reg = _reg(fail_get={f"{_REPO}:7.1"})
    report = audit_coverage(
        registry=reg,
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        check_signed=True,
    )
    # AdapterError -> 2 wins over the unsigned gate's 1
    assert audit_exit_code(report, fail_on_uncovered=False, fail_on_unsigned=True) == 2


def test_outcomes_carry_the_digest() -> None:
    reg = _reg(digests={f"{_REPO}:7.1": "sha256:d71", f"{_REPO}:7.2": "sha256:d72"})
    report = audit_coverage(
        registry=reg, roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[f"{_REPO}:7.1"].digest == "sha256:d71"  # covered carries it
    assert by[f"{_REPO}:7.2"].digest == "sha256:d72"  # uncovered carries it too


def test_read_error_leaves_digest_none() -> None:
    reg = _reg(fail_get={f"{_REPO}:7.1"})
    report = audit_coverage(
        registry=reg, roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[f"{_REPO}:7.1"].error is not None
    assert by[f"{_REPO}:7.1"].digest is None


def _sbom_ref(subject: str, fmt: str = "application/spdx+json") -> Referrer:
    return Referrer(digest="sha256:sbom", artifact_type=fmt, annotations={}, subject_tag=subject)


def test_check_sbom_off_leaves_sbom_none() -> None:
    report = audit_coverage(
        registry=_reg(), roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    assert all(o.sbom is None for o in report.outcomes)
    assert report.counts.with_sbom == 0
    assert report.counts.without_sbom == 0


def test_check_sbom_probes_only_covered() -> None:
    reg = _reg(referrers={_pinned(f"{_REPO}:7.1"): [_sbom_ref(f"{_REPO}:7.1")]})
    report = audit_coverage(
        registry=reg,
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        check_sbom=True,
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[f"{_REPO}:7.1"].sbom is True
    assert by[f"{_REPO}:7.2"].sbom is None  # uncovered -> not probed
    assert report.counts.with_sbom == 1
    assert report.counts.without_sbom == 0


def test_check_sbom_covered_without_referrer_is_without_sbom() -> None:
    report = audit_coverage(
        registry=_reg(),
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        check_sbom=True,
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[f"{_REPO}:7.1"].sbom is False
    assert report.counts.with_sbom == 0
    assert report.counts.without_sbom == 1


def test_check_sbom_matches_cyclonedx_too() -> None:
    cdx_ref = _sbom_ref(f"{_REPO}:7.1", "application/vnd.cyclonedx+json")
    reg = _reg(referrers={_pinned(f"{_REPO}:7.1"): [cdx_ref]})
    report = audit_coverage(
        registry=reg,
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        check_sbom=True,
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[f"{_REPO}:7.1"].sbom is True
    assert by[f"{_REPO}:7.1"].sbom_formats == ["cyclonedx-json"]


def test_check_sbom_reports_every_format_found_sorted() -> None:
    subject = f"{_REPO}:7.1"
    refs = [_sbom_ref(subject), _sbom_ref(subject, "application/vnd.cyclonedx+json")]
    report = audit_coverage(
        registry=_reg(referrers={_pinned(subject): refs}),
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        check_sbom=True,
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[subject].sbom is True
    assert by[subject].sbom_formats == ["cyclonedx-json", "spdx-json"]
    assert by[f"{_REPO}:7.2"].sbom_formats is None  # uncovered -> not probed


def test_check_sbom_without_referrer_reports_no_format() -> None:
    report = audit_coverage(
        registry=_reg(),
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        check_sbom=True,
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[f"{_REPO}:7.1"].sbom is False
    assert by[f"{_REPO}:7.1"].sbom_formats == []


def test_check_sbom_off_leaves_sbom_formats_none() -> None:
    report = audit_coverage(
        registry=_reg(), roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    assert all(o.sbom_formats is None for o in report.outcomes)


def test_report_carries_its_version_marker() -> None:
    report = audit_coverage(
        registry=_reg(), roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    dumped = report.model_dump(by_alias=True)
    assert dumped["apiVersion"] == "knock.io/v1alpha1"
    assert dumped["kind"] == "CoverageReport"
    schema = coverage_report_json_schema()
    assert {"apiVersion", "kind"} <= schema["properties"].keys()


def test_limit_caps_the_walk() -> None:
    report = audit_coverage(
        registry=_reg(), roster=_ROSTER, only_registry=None, label_prefix="io.knock", limit=1
    )
    assert len(report.outcomes) == 1
    assert report.counts.scanned == 1


def test_limit_above_total_returns_all() -> None:
    report = audit_coverage(
        registry=_reg(), roster=_ROSTER, only_registry=None, label_prefix="io.knock", limit=99
    )
    assert report.counts.scanned == 2


def test_limit_none_is_unbounded() -> None:
    report = audit_coverage(
        registry=_reg(), roster=_ROSTER, only_registry=None, label_prefix="io.knock", limit=None
    )
    assert report.counts.scanned == 2


def test_limit_short_circuits_before_second_registry() -> None:
    """islice stops the generator inside the first registry, so ensure_registry_session
    is never called for the second host — its session is never established.

    Non-vacuousness: a companion call with limit=None confirms that WITHOUT the cap,
    both hosts DO get a session (both appear in reg.configured).
    """
    _HOST1 = "reg1.example"
    _HOST2 = "reg2.example"
    _REPO1 = f"{_HOST1}/lib/redis"
    _REPO2 = f"{_HOST2}/lib/nginx"

    roster = {
        "reg1": RegistryConfig(host=_HOST1, username="u1", password="p1"),
        "reg2": RegistryConfig(host=_HOST2, username="u2", password="p2"),
    }

    def _make_reg() -> FakeRegistryPort:
        return FakeRegistryPort(
            repositories={
                _HOST1: ["lib/redis"],
                _HOST2: ["lib/nginx"],
            },
            tags={
                _REPO1: ["7.1", "7.2"],  # two images — limit=1 stops here
                _REPO2: ["1.25"],
            },
            annotations={
                f"{_REPO1}:7.1": {"io.knock.policy": "redis"},
                f"{_REPO1}:7.2": {},
                f"{_REPO2}:1.25": {},
            },
        )

    # With limit=1: only the first image from HOST1 is scanned;
    # HOST2's session is never established.
    reg_limited = _make_reg()
    report = audit_coverage(
        registry=reg_limited,
        roster=roster,
        only_registry=None,
        label_prefix="io.knock",
        limit=1,
    )
    assert report.counts.scanned == 1
    configured_hosts_limited = [host for host, _tls, _ca in reg_limited.configured]
    assert _HOST1 in configured_hosts_limited, "first host must have a session"
    assert _HOST2 not in configured_hosts_limited, (
        "second host must NOT be logged in when limit cuts inside the first"
    )

    # Non-vacuousness: without the cap, BOTH hosts get sessions.
    reg_full = _make_reg()
    audit_coverage(
        registry=reg_full,
        roster=roster,
        only_registry=None,
        label_prefix="io.knock",
        limit=None,
    )
    configured_hosts_full = [host for host, _tls, _ca in reg_full.configured]
    assert _HOST1 in configured_hosts_full
    assert _HOST2 in configured_hosts_full, "without a limit, the second host IS logged in"


def test_audit_of_a_path_prefixed_registry_walks_only_its_namespace() -> None:
    reg = FakeRegistryPort(
        repositories={"ghcr.io": ["acme/redis", "other/redis"]},
        tags={"ghcr.io/acme/redis": ["7.2.0"], "ghcr.io/other/redis": ["7.2.0"]},
        annotations={
            "ghcr.io/acme/redis:7.2.0": {"io.knock.policy": "redis"},
            "ghcr.io/other/redis:7.2.0": {"io.knock.policy": "not-ours"},
        },
    )
    report = audit_coverage(
        registry=reg,
        roster={"ghcr": RegistryConfig(host="ghcr.io/acme")},
        only_registry=None,
        label_prefix="io.knock",
    )
    assert [o.image_ref for o in report.outcomes] == ["ghcr.io/acme/redis:7.2.0"]
    assert report.counts.scanned == 1


_FALLBACK_TAG = "sha256-3821e65d0f6c0d2b0a2a3f5c6e7d8a9b0c1d2e3f405162738495a6b7c8d9e0f1"


def test_referrers_fallback_tags_are_not_audited_as_images() -> None:
    # On a registry without the referrers API, knock's own SBOM/signature referrers are
    # stored under a `sha256-<digest>` tag in the subject's repo. Counting them as images
    # would report a SILENTLY WRONG coverage number (every one of them "uncovered").
    reg = FakeRegistryPort(
        repositories={_HOST: ["lib/redis"]},
        tags={_REPO: ["7.1", _FALLBACK_TAG]},
        annotations={f"{_REPO}:7.1": {"io.knock.policy": "redis"}},
    )
    report = audit_coverage(
        registry=reg, roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    assert [o.image_ref for o in report.outcomes] == [f"{_REPO}:7.1"]
    assert report.counts.scanned == 1
    assert report.counts.uncovered == 0
    assert audit_exit_code(report, fail_on_uncovered=True) == 0


class _FlakyRegistry(FakeRegistryPort):
    """Fails the first `failures` reads of each ref named in `flaky`."""

    def __init__(self, *, flaky: set[str], failures: int, **kw: object) -> None:
        super().__init__(**kw)  # type: ignore[arg-type]
        self._left = dict.fromkeys(flaky, failures)

    def _maybe_fail(self, ref: str) -> None:
        if self._left.get(ref, 0) > 0:
            self._left[ref] -= 1
            raise RegctlError(f"503 on {ref}")

    def list_tags(self, repo_ref: str) -> list[str]:
        self._maybe_fail(repo_ref)
        return super().list_tags(repo_ref)

    def get_annotations(self, image_ref: str) -> tuple[str, dict[str, str]]:
        self._maybe_fail(image_ref)
        return super().get_annotations(image_ref)


_FLEET = [f"team/app{i:02d}" for i in range(30)]


def _fleet(*, flaky: set[str] = frozenset(), failures: int = 0) -> _FlakyRegistry:  # type: ignore[assignment]
    return _FlakyRegistry(
        flaky=flaky,
        failures=failures,
        repositories={_HOST: list(_FLEET)},
        tags={f"{_HOST}/{r}": ["1", "2"] for r in _FLEET},
        annotations={f"{_HOST}/{r}:1": {"io.knock.policy": r} for r in _FLEET},
    )


def _audit(registry: FakeRegistryPort, **kw: object) -> audit_module.CoverageReport:
    return audit_coverage(  # type: ignore[arg-type]
        registry=registry,
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        **kw,
    )


def test_probes_target_the_digest_not_the_tag() -> None:
    reg = _reg()
    _audit(reg, check_signed=True, check_sbom=True)
    assert {ref for ref, _type in reg.listed_referrers} == {_pinned(f"{_REPO}:7.1")}


def test_report_is_identical_whatever_the_concurrency() -> None:
    assert _audit(_fleet(), max_concurrency=1) == _audit(_fleet(), max_concurrency=8)


def test_shards_audit_each_image_exactly_once() -> None:
    whole = [o.image_ref for o in _audit(_fleet()).outcomes]
    shards = [_audit(_fleet(), shard_index=i, shard_count=4) for i in range(4)]
    assert sorted(o.image_ref for s in shards for o in s.outcomes) == sorted(whole)
    assert all(s.outcomes for s in shards)  # non-vacuous: no shard took everything


def test_shard_is_named_in_the_report_only_when_sharded() -> None:
    shard = _audit(_fleet(), shard_index=3, shard_count=20).shard
    assert shard is not None and (shard.index, shard.count) == (3, 20)
    assert _audit(_fleet()).shard is None


@pytest.mark.parametrize("ref", [f"{_HOST}/team/app07", f"{_HOST}/team/app07:1"])
def test_a_read_that_fails_once_is_recovered(ref: str) -> None:
    assert _audit(_fleet(flaky={ref}, failures=1), max_concurrency=4) == _audit(_fleet())


def test_an_unlistable_repository_is_reported_and_fails_the_audit() -> None:
    broken = f"{_HOST}/team/app07"
    report = _audit(_fleet(flaky={broken}, failures=2))
    assert [r.repository for r in report.repository_errors] == [broken]
    assert report.counts.repositories_errored == 1
    assert report.counts.scanned == 58  # the other 29 repositories, two tags each
    assert audit_exit_code(report, fail_on_uncovered=False) == 2  # AdapterError -> 2


def test_limit_skips_an_unlistable_repository() -> None:
    report = _audit(_fleet(flaky={f"{_HOST}/team/app00"}, failures=2), limit=1)
    assert [o.image_ref for o in report.outcomes] == [f"{_HOST}/team/app01:1"]


def test_a_gate_refuses_a_registry_that_lists_nothing() -> None:
    with pytest.raises(ConfigError, match="harbor"):
        _audit(FakeRegistryPort(), require_repositories=True)
    assert _audit(FakeRegistryPort()).counts.scanned == 0


def test_a_gate_accepts_a_shard_that_owns_nothing() -> None:
    reports = [
        _audit(_reg(), require_repositories=True, shard_index=i, shard_count=20) for i in range(20)
    ]
    assert sum(1 for r in reports if r.counts.scanned == 0) == 19


def test_progress_is_reported_in_steps(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(audit_module, "PROGRESS_EVERY", 25)
    seen: list[int] = []
    _audit(_fleet(), on_progress=seen.append)
    assert seen == [25, 50]


# --- refusals before any registry call ---------------------------------------------------------


def _untouched(reg: FakeRegistryPort) -> bool:
    return not (reg.configured or reg.logins or reg.listed_tags or reg.got_annotations)


@pytest.mark.parametrize(
    ("kw", "match"),
    [
        ({"shard_count": 4}, "--shard-index is required"),
        ({"shard_index": 4, "shard_count": 4}, "--shard-index"),
        ({"shard_index": 7, "shard_count": 4}, "--shard-index"),
        ({"shard_index": -1, "shard_count": 4}, "--shard-index"),
        ({"shard_index": 0, "shard_count": 0}, "--shard-count must be at least 1"),
        ({"shard_index": 0, "shard_count": -2}, "--shard-count must be at least 1"),
        ({"max_concurrency": 0}, "--concurrency"),
        ({"max_concurrency": -1}, "--concurrency"),
        ({"require_repositories": True, "limit": 100}, "--limit"),
    ],
)
def test_a_nonsensical_audit_is_refused_before_any_registry_call(
    kw: dict[str, int], match: str
) -> None:
    reg = _fleet()
    with pytest.raises(ConfigError, match=match):
        _audit(reg, **kw)
    assert _untouched(reg)


def test_a_gate_refuses_an_empty_roster() -> None:
    reg = FakeRegistryPort()
    with pytest.raises(ConfigError, match="KNOCK_REGISTRIES"):
        audit_coverage(
            registry=reg,
            roster={},
            only_registry=None,
            label_prefix="io.knock",
            require_repositories=True,
        )
    assert _untouched(reg)
    empty = audit_coverage(
        registry=reg, roster={}, only_registry=None, label_prefix="io.knock"
    )  # no gate: behaviour unchanged
    assert empty.counts.scanned == 0


def test_a_limit_without_a_gate_is_accepted() -> None:
    assert _audit(_fleet(), limit=3).counts.scanned == 3


# --- the audit reads in parallel, over open sessions, by full repository name ------------------


class _BarrierRegistry(FakeRegistryPort):
    """Every read waits for two others: only three simultaneous readers get through."""

    def __init__(self, *, stage: str, **kw: object) -> None:
        super().__init__(**kw)  # type: ignore[arg-type]
        self._stage = stage
        self._barrier = threading.Barrier(3, timeout=5)

    def list_tags(self, repo_ref: str) -> list[str]:
        if self._stage == "tags":
            self._barrier.wait()
        return super().list_tags(repo_ref)

    def get_annotations(self, image_ref: str) -> tuple[str, dict[str, str]]:
        if self._stage == "images":
            self._barrier.wait()
        return super().get_annotations(image_ref)


@pytest.mark.parametrize("stage", ["tags", "images"])
def test_reads_really_run_concurrently(stage: str) -> None:
    reg = _BarrierRegistry(
        stage=stage,
        repositories={_HOST: list(_FLEET)},
        tags={f"{_HOST}/{r}": ["1", "2"] for r in _FLEET},
    )
    assert _audit(reg, max_concurrency=3).counts.scanned == 60


class _Journal(FakeRegistryPort):
    def __init__(self, **kw: object) -> None:
        super().__init__(**kw)  # type: ignore[arg-type]
        self.events: list[str] = []

    def configure_registry(self, host: str, *, tls_verify: bool, ca_cert: str | None) -> None:
        self.events.append(f"configure {host}")
        super().configure_registry(host, tls_verify=tls_verify, ca_cert=ca_cert)

    def list_repositories(self, registry: str) -> list[str]:
        if registry == "b.example":
            time.sleep(0.3)  # a worker that is already running would list tags meanwhile
        return super().list_repositories(registry)

    def list_tags(self, repo_ref: str) -> list[str]:
        self.events.append(f"tags {repo_ref}")
        return super().list_tags(repo_ref)


def test_every_session_is_open_before_a_worker_starts() -> None:
    reg = _Journal(
        repositories={"a.example": ["x"], "b.example": ["y"]},
        tags={"a.example/x": ["1"], "b.example/y": ["1"]},
    )
    roster = {"a": RegistryConfig(host="a.example"), "b": RegistryConfig(host="b.example")}
    audit_coverage(
        registry=reg, roster=roster, only_registry=None, label_prefix="io.knock", max_concurrency=4
    )
    first_read = next(i for i, e in enumerate(reg.events) if e.startswith("tags"))
    assert {e for e in reg.events[:first_read]} == {"configure a.example", "configure b.example"}


def test_ownership_hashes_the_full_registry_and_repository_name() -> None:
    differs_from_the_bare_name = False
    for shard in range(4):
        audited = {
            o.image_ref.rsplit(":", 1)[0]
            for o in _audit(_fleet(), shard_index=shard, shard_count=4).outcomes
        }
        full = {
            f"{_HOST}/{r}" for r in _FLEET if owns(f"{_HOST}/{r}", shard_index=shard, shard_count=4)
        }
        bare = {f"{_HOST}/{r}" for r in _FLEET if owns(r, shard_index=shard, shard_count=4)}
        assert audited == full
        differs_from_the_bare_name |= full != bare
    assert differs_from_the_bare_name  # else this test could not tell the two names apart


def test_shard_zero_of_many_is_named_in_the_report() -> None:
    assert _audit(_fleet(), shard_index=0, shard_count=2).shard == AuditShard(index=0, count=2)


def test_an_empty_second_entry_fails_the_gate_and_is_named() -> None:
    reg = FakeRegistryPort(repositories={"a.example": ["x"]}, tags={"a.example/x": ["1"]})
    roster = {"a": RegistryConfig(host="a.example"), "b": RegistryConfig(host="b.example")}
    with pytest.raises(ConfigError, match="'b'"):
        audit_coverage(
            registry=reg,
            roster=roster,
            only_registry=None,
            label_prefix="io.knock",
            require_repositories=True,
        )


# --- counts of repositories, overlapping entries -----------------------------------------------


def test_repositories_are_counted_with_and_without_images() -> None:
    reg = _FlakyRegistry(
        flaky={f"{_HOST}/team/broken"},
        failures=2,
        repositories={_HOST: ["team/ok", "team/empty", "team/fallback", "team/broken"]},
        tags={
            f"{_HOST}/team/ok": ["1"],
            f"{_HOST}/team/fallback": ["sha256-" + "0" * 64],
            f"{_HOST}/team/broken": ["1"],
        },
    )
    report = _audit(reg)
    assert report.counts.repositories == 4
    assert report.counts.repositories_errored == 1
    assert report.counts.repositories_without_images == 2  # empty and fallback-only
    assert report.counts.scanned == 1
    assert audit_exit_code(report, fail_on_uncovered=False) == 2


def test_overlapping_entries_read_each_repository_once() -> None:
    reg = FakeRegistryPort(
        repositories={_HOST: ["acme/x", "lib/y"]},
        tags={f"{_HOST}/acme/x": ["1"], f"{_HOST}/lib/y": ["1"]},
    )
    roster = {
        "all": RegistryConfig(host=_HOST),
        "acme": RegistryConfig(host=f"{_HOST}/acme"),
    }
    report = audit_coverage(
        registry=reg, roster=roster, only_registry=None, label_prefix="io.knock"
    )
    assert [o.image_ref for o in report.outcomes] == [f"{_HOST}/acme/x:1", f"{_HOST}/lib/y:1"]
    assert report.counts.repositories == 2
    assert sorted(reg.listed_tags) == [f"{_HOST}/acme/x", f"{_HOST}/lib/y"]


# --- an interrupted audit does not wait for its queue ------------------------------------------


class _InterruptedRegistry(FakeRegistryPort):
    """app00 fails once, then blows up on its retry while the other listings are still queued."""

    def __init__(self, **kw: object) -> None:
        super().__init__(**kw)  # type: ignore[arg-type]
        self._gate = threading.Event()
        self._calls = 0
        self._lock = threading.Lock()

    def list_tags(self, repo_ref: str) -> list[str]:
        if repo_ref.endswith("/app00"):
            with self._lock:
                self._calls += 1
                call = self._calls
            if call == 1:
                raise RegctlError("503")
            self._gate.set()
            raise RuntimeError("interrupted")
        self._gate.wait(5)
        time.sleep(0.02)  # a margin for the cancellation to land before the queue drains
        return super().list_tags(repo_ref)


def test_an_unexpected_error_does_not_wait_for_the_queue() -> None:
    reg = _InterruptedRegistry(
        repositories={_HOST: list(_FLEET)},
        tags={f"{_HOST}/{r}": ["1"] for r in _FLEET},
    )
    with pytest.raises(RuntimeError, match="interrupted"):
        _audit(reg, max_concurrency=1)
    assert len(reg.listed_tags) < 10  # unfixed: all 30 are listed before the error surfaces


# --- odd manifests and gates that would pass on nothing ----------------------------------------


def test_an_image_whose_annotations_cannot_be_read_is_an_error_on_that_image() -> None:
    # A number as an annotation value: regctl cannot read the manifest.
    reg = FakeRegistryPort(
        repositories={_HOST: ["lib/redis"]},
        tags={_REPO: ["1", "2"]},
        annotations={f"{_REPO}:2": {"io.knock.policy": "redis"}},
        fail_get={f"{_REPO}:1"},
    )
    report = audit_coverage(
        registry=reg, roster=_ROSTER, only_registry=None, label_prefix="io.knock"
    )
    by = {o.image_ref: o for o in report.outcomes}
    assert by[f"{_REPO}:1"].error is not None
    assert by[f"{_REPO}:2"].error is None and by[f"{_REPO}:2"].covered
    assert audit_exit_code(report, fail_on_uncovered=False) == 2


def _no_images() -> FakeRegistryPort:
    return FakeRegistryPort(repositories={_HOST: list(_FLEET)})


def test_a_gate_refuses_repositories_that_hold_no_image() -> None:
    with pytest.raises(ConfigError, match="no image"):
        _audit(_no_images(), require_repositories=True)
    assert _audit(_no_images()).counts.repositories == 30  # no gate: reported, not refused


def test_a_gate_on_a_shard_accepts_having_no_image() -> None:
    report = _audit(_no_images(), require_repositories=True, shard_index=0, shard_count=2)
    assert report.counts.scanned == 0


def test_a_gate_lets_repository_errors_speak_rather_than_no_image() -> None:
    reg = _FlakyRegistry(
        flaky={f"{_HOST}/team/app00"}, failures=2, repositories={_HOST: ["team/app00"]}
    )
    report = _audit(reg, require_repositories=True)
    assert report.counts.repositories_errored == 1


def test_a_missing_index_is_shard_zero_of_one() -> None:
    assert _audit(_fleet(), shard_count=1) == _audit(_fleet(), shard_index=0, shard_count=1)
    assert _audit(_fleet()).shard is None


# --- the catalog read gets a second attempt ----------------------------------------------------


class _FlakyCatalog(FakeRegistryPort):
    def __init__(self, *, failures: int, error: Exception, **kw: object) -> None:
        super().__init__(**kw)  # type: ignore[arg-type]
        self.failures = failures
        self.error = error
        self.catalog_reads = 0

    def list_repositories(self, registry: str) -> list[str]:
        self.catalog_reads += 1
        if self.catalog_reads <= self.failures:
            raise self.error
        return super().list_repositories(registry)


def _catalog(failures: int, error: Exception) -> _FlakyCatalog:
    return _FlakyCatalog(
        failures=failures,
        error=error,
        repositories={_HOST: ["lib/redis"]},
        tags={_REPO: ["7.1"]},
    )


def test_a_catalog_read_that_fails_once_is_recovered() -> None:
    reg = _catalog(1, RegctlError("503"))
    assert _audit(reg).counts.scanned == 1
    assert reg.catalog_reads == 2


def test_a_catalog_read_that_fails_twice_fails_the_audit() -> None:
    reg = _catalog(2, RegctlError("503"))
    with pytest.raises(RegctlError):
        _audit(reg)
    assert reg.catalog_reads == 2


def test_an_unexpected_error_in_the_catalog_read_is_not_retried() -> None:
    reg = _catalog(1, RuntimeError("bug"))
    with pytest.raises(RuntimeError):
        _audit(reg)
    assert reg.catalog_reads == 1


# --- a perimeter: named repositories, or a prefix --------------------------------------------


class _NoCatalog(FakeRegistryPort):
    """A registry whose catalog is off limits, as it is to an account limited to one project."""

    def __init__(self, **kw: object) -> None:
        super().__init__(**kw)  # type: ignore[arg-type]
        self.catalog_reads = 0

    def list_repositories(self, registry: str) -> list[str]:
        self.catalog_reads += 1
        raise RegctlError(f"unauthorized: catalog of {registry}")


class _UnreadableTags(FakeRegistryPort):
    def __init__(self, *, unreadable: set[str], **kw: object) -> None:
        super().__init__(**kw)  # type: ignore[arg-type]
        self.unreadable = unreadable

    def list_tags(self, repo_ref: str) -> list[str]:
        if repo_ref in self.unreadable:
            raise RegctlError(f"unauthorized: {repo_ref}")
        return super().list_tags(repo_ref)


def _stamped(*refs: str) -> dict[str, dict[str, str]]:
    return {ref: {"io.knock.policy": "p"} for ref in refs}


def _two_projects(registry_cls: type[FakeRegistryPort] = FakeRegistryPort, **kw: object):
    return registry_cls(
        repositories={_HOST: ["lib/redis", "lib/nginx", "lib2/other", "app/web"]},
        tags={
            f"{_HOST}/lib/redis": ["7"],
            f"{_HOST}/lib/nginx": ["1"],
            f"{_HOST}/lib2/other": ["9"],
            f"{_HOST}/app/web": ["3"],
        },
        annotations=_stamped(
            f"{_HOST}/lib/redis:7",
            f"{_HOST}/lib/nginx:1",
            f"{_HOST}/lib2/other:9",
            f"{_HOST}/app/web:3",
        ),
        **kw,
    )


def test_named_repositories_are_audited_without_reading_the_catalog() -> None:
    reg = _two_projects(_NoCatalog)
    report = _audit(reg, repositories=["lib/redis", "app/web"])
    assert {o.image_ref for o in report.outcomes} == {
        f"{_HOST}/lib/redis:7",
        f"{_HOST}/app/web:3",
    }
    assert reg.catalog_reads == 0
    assert report.counts.repositories == 2
    assert audit_exit_code(report, fail_on_uncovered=True) == 0


def test_a_named_repository_that_cannot_be_read_is_reported_and_the_rest_audited() -> None:
    reg = _two_projects(_UnreadableTags, unreadable={f"{_HOST}/app/web"})
    report = _audit(reg, repositories=["lib/redis", "app/web"])
    assert [o.image_ref for o in report.outcomes] == [f"{_HOST}/lib/redis:7"]
    assert [r.repository for r in report.repository_errors] == [f"{_HOST}/app/web"]
    assert audit_exit_code(report, fail_on_uncovered=False) == 2


def test_a_repository_prefix_keeps_its_own_namespace_only() -> None:
    reg = _two_projects()
    report = _audit(reg, repository_prefix="lib")
    # `lib2/other` is a sibling namespace and `app/web` another project.
    assert {o.image_ref for o in report.outcomes} == {
        f"{_HOST}/lib/redis:7",
        f"{_HOST}/lib/nginx:1",
    }
    assert report.counts.repositories == 2


def test_a_trailing_slash_on_the_prefix_is_the_same_prefix() -> None:
    assert _audit(_two_projects(), repository_prefix="lib/") == _audit(
        _two_projects(), repository_prefix="lib"
    )


def test_the_report_records_the_perimeter() -> None:
    named = _audit(_two_projects(_NoCatalog), repositories=["lib/redis"])
    assert named.perimeter is not None
    assert named.perimeter.repositories == ["lib/redis"]
    assert named.perimeter.repository_prefix is None
    prefixed = _audit(_two_projects(), repository_prefix="lib")
    assert prefixed.perimeter is not None
    assert prefixed.perimeter.repository_prefix == "lib"
    assert prefixed.perimeter.repositories is None
    assert _audit(_two_projects()).perimeter is None


def test_a_perimeter_composes_with_shards() -> None:
    names = ["lib/redis", "lib/nginx", "app/web"]
    seen: list[str] = []
    for index in (0, 1):
        report = _audit(
            _two_projects(_NoCatalog), repositories=names, shard_index=index, shard_count=2
        )
        seen += [o.image_ref for o in report.outcomes]
    assert sorted(seen) == sorted(
        [f"{_HOST}/lib/redis:7", f"{_HOST}/lib/nginx:1", f"{_HOST}/app/web:3"]
    )


def test_names_and_prefix_cannot_be_combined() -> None:
    with pytest.raises(ConfigError, match="repository-prefix"):
        _audit(_two_projects(), repositories=["lib/redis"], repository_prefix="lib")


@pytest.mark.parametrize("name", ["", "  ", "/lib/redis", "lib/redis/", "harbor.example/lib/redis"])
def test_a_malformed_repository_name_is_refused(name: str) -> None:
    with pytest.raises(ConfigError, match="repository"):
        _audit(_two_projects(_NoCatalog), repositories=[name])


def test_named_repositories_need_one_registry() -> None:
    roster = {"a": RegistryConfig(host="a.example"), "b": RegistryConfig(host="b.example")}
    with pytest.raises(ConfigError, match="--registry"):
        audit_coverage(
            registry=_two_projects(_NoCatalog),
            roster=roster,
            only_registry=None,
            label_prefix="io.knock",
            repositories=["lib/redis"],
        )


def test_a_named_repository_outside_the_namespace_of_the_entry_is_refused() -> None:
    roster = {"acme": RegistryConfig(host=f"{_HOST}/lib")}
    with pytest.raises(ConfigError, match="lib"):
        audit_coverage(
            registry=_two_projects(_NoCatalog),
            roster=roster,
            only_registry=None,
            label_prefix="io.knock",
            repositories=["app/web"],
        )


def test_a_gate_refuses_a_prefix_that_matches_nothing() -> None:
    with pytest.raises(ConfigError, match="prefix"):
        _audit(_two_projects(), repository_prefix="missing", require_repositories=True)
    # Without a gate, an empty perimeter is an empty report, not an error.
    assert _audit(_two_projects(), repository_prefix="missing").counts.scanned == 0


def _in_place_report(attestor: FakeAttestor | None, *, referrer: bool = True) -> CoverageReport:
    subject = _pinned(f"{_REPO}:7.2")
    return audit_coverage(
        registry=_reg(referrers={subject: [_cosign_ref(subject)]} if referrer else {}),
        roster=_ROSTER,
        only_registry=None,
        label_prefix="io.knock",
        check_in_place=True,
        attestor=attestor,
    )


def _says_in_place() -> dict[str, list[dict[str, object]]]:
    subject = _pinned(f"{_REPO}:7.2")
    return {subject: [build_in_place_statement(subject_name=subject, subject_digest="sha256:x")]}


def test_in_place_tells_an_admitted_image_from_a_gap() -> None:
    report = _in_place_report(FakeAttestor(image_signed=True, statements=_says_in_place()))
    by = {o.image_ref: o.admitted_in_place for o in report.outcomes}
    assert by == {f"{_REPO}:7.1": None, f"{_REPO}:7.2": True}
    assert (report.counts.uncovered, report.counts.admitted_in_place) == (1, 1)
    assert audit_exit_code(report, fail_on_uncovered=True) == 0


@pytest.mark.parametrize(
    "attestor",
    [
        FakeAttestor(image_signed=False, statements=_says_in_place()),  # not by the admission key
        FakeAttestor(image_signed=True),  # admitted through knock, then lost its stamp
    ],
)
def test_in_place_needs_the_signature_and_the_statement(attestor: FakeAttestor) -> None:
    report = _in_place_report(attestor)
    assert report.counts.admitted_in_place == 0
    assert audit_exit_code(report, fail_on_uncovered=True) == 1


def test_in_place_verifies_nothing_on_a_bare_image() -> None:
    attestor = FakeAttestor(image_signed=True)
    assert _in_place_report(attestor, referrer=False).counts.admitted_in_place == 0
    assert attestor.signature_verified == []


def test_in_place_reports_what_it_could_not_verify() -> None:
    report = _in_place_report(FakeAttestor(fail=True))
    assert report.counts.errored == 1
    assert audit_exit_code(report, fail_on_uncovered=False) == 2


def test_in_place_needs_a_signer() -> None:
    with pytest.raises(ConfigError, match="KNOCK_ATTEST_SIGNER"):
        _in_place_report(None)
