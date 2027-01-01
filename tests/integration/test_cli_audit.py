from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from typer.testing import CliRunner

from knock.cli import audit as audit_cli
from knock.cli.main import app
from knock.errors import ConfigError
from knock.use_cases.audit import coverage_report_json_schema

runner = CliRunner()


def _env(monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path) -> None:
    monkeypatch.setenv("PATH", f"{fake_bin_path}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv(
        "KNOCK_REGISTRIES", json.dumps({"harbor": {"host": "harbor.example", "tls_verify": False}})
    )
    monkeypatch.setenv("KNOCK_LOG_FORMAT", "json")


def test_audit_reports_uncovered_exit_0_by_default(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    result = runner.invoke(app, ["audit"])
    assert result.exit_code == 0, result.stdout
    data = json.loads(result.stdout)
    assert data["counts"]["uncovered"] >= 1


def test_audit_fail_on_uncovered_flips_exit_to_1(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    result = runner.invoke(app, ["audit", "--fail-on-uncovered"])
    assert result.exit_code == 1, result.stdout


def test_audit_all_covered_passes_gate(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "coverage-covered")
    result = runner.invoke(app, ["audit", "--fail-on-uncovered"])
    assert result.exit_code == 0, result.stdout
    data = json.loads(result.stdout)
    assert data["counts"]["uncovered"] == 0
    assert data["counts"]["covered"] >= 1


def test_audit_signed_reports_signed_count(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "coverage-signed")
    result = runner.invoke(app, ["audit", "--signed"])
    assert result.exit_code == 0, result.stdout
    data = json.loads(result.stdout)
    assert data["counts"]["signed"] >= 1
    assert data["counts"]["unsigned"] == 0


def test_audit_fail_on_unsigned_flips_exit_to_1(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    # covered but no cosign referrer -> unsigned
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "coverage-covered")
    result = runner.invoke(app, ["audit", "--fail-on-unsigned"])  # implies --signed
    assert result.exit_code == 1, result.stdout
    data = json.loads(result.stdout)
    assert data["counts"]["unsigned"] >= 1


def test_audit_sbom_reports_with_sbom_count(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "coverage-sbom")
    result = runner.invoke(app, ["audit", "--sbom"])
    assert result.exit_code == 0, result.stdout
    data = json.loads(result.stdout)
    assert data["counts"]["with_sbom"] >= 1
    assert data["counts"]["without_sbom"] == 0
    # per-outcome digest flows through
    assert all(o["digest"] == f"sha256:{'0' * 64}" for o in data["outcomes"])
    assert data["apiVersion"] == "knock.io/v1alpha1"
    assert data["kind"] == "CoverageReport"
    assert all(o["sbom_formats"] for o in data["outcomes"])
    jsonschema.validate(instance=data, schema=coverage_report_json_schema())


def test_audit_limit_caps_scanned(monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    result = runner.invoke(app, ["audit", "--limit", "1"])
    assert result.exit_code == 0, result.stdout
    data = json.loads(result.stdout)
    assert data["counts"]["scanned"] == 1


def test_audit_of_a_path_prefixed_registry_uses_the_bare_host_and_walks_only_its_namespace(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path, tmp_path: Path
) -> None:
    log = tmp_path / "regctl.log"
    monkeypatch.setenv("PATH", f"{fake_bin_path}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv(
        "KNOCK_REGISTRIES",
        json.dumps({"ghcr": {"host": "ghcr.io/acme", "username": "u", "password": "p"}}),
    )
    monkeypatch.setenv("KNOCK_LOG_FORMAT", "json")
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "ghcr-namespaced")
    monkeypatch.setenv("FAKE_REGCTL_LOG", str(log))

    result = runner.invoke(app, ["audit"])
    assert result.exit_code == 0, result.stdout

    argv = log.read_text().splitlines()
    assert "registry login --user u --pass-stdin ghcr.io" in argv
    # the catalog is requested from the bare host, on every page
    listings = [line for line in argv if line.startswith("repo ls ")]
    assert listings
    assert all(line.split()[-1] == "ghcr.io" for line in listings)
    # the namespace filter is applied to the catalog, not to the catalog request
    assert any("ghcr.io/acme/redis" in line for line in argv)
    # Matched on the bare `other/redis`, not on a composed ref: the pre-filter bug emitted
    # the out-of-namespace repo as `ghcr.io/acme/other/redis`, so pinning the composed
    # `ghcr.io/other/redis` would have stayed green against the very shape it guards.
    # `repo ls` is left out: paging the catalog names its last entry, whoever owns it.
    assert not any("other/redis" in line for line in argv if not line.startswith("repo ls"))


@pytest.mark.parametrize(
    "args",
    [
        ["--shard-index", "1"],
        ["--shard-count", "20"],
        ["--shard-count", "20", "--fail-on-uncovered"],
        ["--shard-index", "2", "--shard-count", "2"],
        ["--limit", "1", "--fail-on-uncovered"],
        ["--limit", "1", "--fail-on-unsigned"],
        ["--repository", "lib/redis", "--repository-prefix", "lib"],
        ["--repository", "/lib/redis"],
        ["--repository", "harbor.example/lib/redis"],
        ["--repository-prefix", "/"],
    ],
)
def test_audit_refuses_bad_options_before_any_registry_call(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path, tmp_path: Path, args: list[str]
) -> None:
    log = tmp_path / "regctl.log"
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_LOG", str(log))
    result = runner.invoke(app, ["audit", *args])
    assert isinstance(result.exception, ConfigError)
    assert not log.exists()


def test_audit_gate_refuses_a_registry_that_lists_nothing(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "empty")
    assert runner.invoke(app, ["audit"]).exit_code == 0
    gated = runner.invoke(app, ["audit", "--fail-on-uncovered"])
    assert isinstance(gated.exception, ConfigError)


def test_audit_gate_refuses_an_empty_roster(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path, tmp_path: Path
) -> None:
    log = tmp_path / "regctl.log"
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("KNOCK_REGISTRIES", "{}")
    monkeypatch.setenv("FAKE_REGCTL_LOG", str(log))
    gated = runner.invoke(app, ["audit", "--fail-on-uncovered"])
    assert isinstance(gated.exception, ConfigError)
    assert not log.exists()


def test_audit_refuses_a_negative_limit(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    result = runner.invoke(app, ["audit", "--limit", "-1"])
    assert result.exit_code == 2
    assert result.exception is None or isinstance(result.exception, SystemExit)


def test_audit_text_summary_shows_repository_counts(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("KNOCK_LOG_FORMAT", "text")
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    out = runner.invoke(app, ["audit"]).stdout
    assert "repositories=2" in out
    assert "repositories_without_images=0" in out


def test_audit_sharded_report_matches_the_published_schema(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    args = ["audit", "--shard-index", "3", "--shard-count", "20", "-j", "8"]
    data = json.loads(runner.invoke(app, args).stdout)
    assert data["shard"] == {"index": 3, "count": 20}
    jsonschema.validate(instance=data, schema=coverage_report_json_schema())


def test_audit_text_summary_names_the_shard(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("KNOCK_LOG_FORMAT", "text")
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    sharded = runner.invoke(app, ["audit", "--shard-index", "3", "--shard-count", "20"])
    assert " shard=3/20" in sharded.stdout
    assert "shard=" not in runner.invoke(app, ["audit"]).stdout
    assert "shard=" not in runner.invoke(app, ["audit", "--shard-count", "1"]).stdout


def _spy_concurrency(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    seen: list[int] = []
    real = audit_cli.audit_coverage

    def spy(**kwargs: Any) -> Any:
        seen.append(kwargs["max_concurrency"])
        return real(**kwargs)

    monkeypatch.setattr(audit_cli, "audit_coverage", spy)
    return seen


@pytest.mark.parametrize(
    ("env", "args", "expected"),
    [
        (None, [], 4),  # the Settings default
        ("7", [], 7),  # KNOCK_MAX_CONCURRENCY alone
        (None, ["-j", "3"], 3),  # the option alone
        ("7", ["--concurrency", "3"], 3),  # both: the option wins
    ],
)
def test_audit_concurrency_comes_from_the_option_then_the_variable(
    monkeypatch: pytest.MonkeyPatch,
    fake_bin_path: Path,
    env: str | None,
    args: list[str],
    expected: int,
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    monkeypatch.delenv("KNOCK_MAX_CONCURRENCY", raising=False)
    if env is not None:
        monkeypatch.setenv("KNOCK_MAX_CONCURRENCY", env)
    seen = _spy_concurrency(monkeypatch)
    assert runner.invoke(app, ["audit", *args]).exit_code == 0
    assert seen == [expected]


@pytest.mark.parametrize("log_format", ["json", "text"])
def test_audit_reports_an_unlistable_repository_and_fails(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path, log_format: str
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("KNOCK_LOG_FORMAT", log_format)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos-one-unlistable")
    result = runner.invoke(app, ["audit"])
    assert result.exit_code == 2, result.stdout
    if log_format == "json":
        data = json.loads(result.stdout)
        assert [r["repository"] for r in data["repository_errors"]] == ["harbor.example/lib/redis"]
        assert data["counts"]["scanned"] == 1
    else:
        assert "ERROR     harbor.example/lib/redis" in result.stdout
        assert "repositories_errored=1" in result.stdout


def test_audit_progress_goes_to_stderr_not_into_the_report(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    monkeypatch.setattr("knock.use_cases.audit.PROGRESS_EVERY", 1)
    result = runner.invoke(app, ["audit"])
    assert json.loads(result.stdout)["counts"]["scanned"] == 2
    assert "audit_progress" in result.stderr


def test_audit_named_repository_never_reads_the_catalog(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path, tmp_path: Path
) -> None:
    log = tmp_path / "regctl.log"
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    monkeypatch.setenv("FAKE_REGCTL_LOG", str(log))
    result = runner.invoke(app, ["audit", "--repository", "lib/redis"])
    assert result.exit_code == 0, result.stdout
    data = json.loads(result.stdout)
    assert data["perimeter"] == {"repositories": ["lib/redis"], "repository_prefix": None}
    assert data["counts"]["repositories"] == 1
    assert {o["image_ref"] for o in data["outcomes"]} == {"harbor.example/lib/redis:7.2.0"}
    assert "repo ls" not in log.read_text()
    jsonschema.validate(instance=data, schema=coverage_report_json_schema())


def test_audit_repository_prefix_reads_the_catalog_and_keeps_the_namespace(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path, tmp_path: Path
) -> None:
    log = tmp_path / "regctl.log"
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    monkeypatch.setenv("FAKE_REGCTL_LOG", str(log))
    data = json.loads(runner.invoke(app, ["audit", "--repository-prefix", "lib"]).stdout)
    assert data["perimeter"] == {"repositories": None, "repository_prefix": "lib"}
    assert data["counts"]["repositories"] == 2
    assert "repo ls" in log.read_text()
    narrower = json.loads(runner.invoke(app, ["audit", "--repository-prefix", "lib/redis"]).stdout)
    assert narrower["counts"]["repositories"] == 0  # `lib/redis` is a repository, not a namespace


def test_audit_gate_refuses_a_prefix_that_matches_nothing(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    result = runner.invoke(app, ["audit", "--repository-prefix", "missing", "--fail-on-uncovered"])
    assert isinstance(result.exception, ConfigError)


def test_audit_text_summary_names_the_perimeter(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    _env(monkeypatch, fake_bin_path)
    monkeypatch.setenv("KNOCK_LOG_FORMAT", "text")
    monkeypatch.setenv("FAKE_REGCTL_SCENARIO", "repos")
    assert (
        "perimeter=repositories(1)"
        in runner.invoke(app, ["audit", "--repository", "lib/redis"]).stdout
    )
    assert (
        "perimeter=prefix(lib)"
        in runner.invoke(app, ["audit", "--repository-prefix", "lib"]).stdout
    )


def test_audit_in_place_needs_a_signer(
    monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path
) -> None:
    monkeypatch.setenv("KNOCK_REGISTRIES", '{"r": {"host": "harbor.corp"}}')
    result = runner.invoke(app, ["audit", "--in-place"])
    assert isinstance(result.exception, ConfigError)
