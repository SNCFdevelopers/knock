from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from knock.cli.main import app
from knock.errors import ConfigError

D = "sha256:" + "a" * 64
IMAGE = f"harbor.corp/apps/web@{D}"
REPORT = {
    "request": {"digest": D, "timestamp": "2026-12-30T12:00:00+00:00"},
    "playbooks": [{"ruleset_hash": "sha256:" + "f" * 64, "conclusion": "accepted"}],
}


@pytest.fixture
def report(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_bin_path: Path) -> Path:
    monkeypatch.setenv("KNOCK_ATTEST_SIGNER", "key")
    monkeypatch.setenv("KNOCK_ATTEST_KEY_REF", "/keys/admission.pub")
    monkeypatch.setenv("KNOCK_ADMIT_IN_PLACE", '["harbor.corp/apps"]')
    monkeypatch.setenv("FAKE_COSIGN_VERIFY_SCENARIO", "none")
    monkeypatch.setenv("FAKE_COSIGN_SIGVERIFY_SCENARIO", "none")
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(tmp_path / "cosign.log"))
    path = tmp_path / "report.json"
    path.write_text(json.dumps(REPORT))
    return path


def _admit(report: Path):
    return CliRunner().invoke(app, ["admit", IMAGE, "--report", str(report)])


def test_signs_the_image_last(report: Path, tmp_path: Path) -> None:
    result = _admit(report)
    assert result.exit_code == 0, result.output
    assert result.stdout == f"admitted  {IMAGE}\n"
    calls = [line.split()[0] for line in (tmp_path / "cosign.log").read_text().splitlines()]
    assert [c for c in calls if not c.startswith("verify")] == ["attest"] * 3 + ["sign"]


def test_refuses_to_admit_with_a_key_that_does_not(
    report: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("KNOCK_ATTEST_ADMISSION_SIGNER", '{"key": "/keys/other.pub"}')
    assert isinstance(_admit(report).exception, ConfigError)


def test_refuses_an_unreadable_report(report: Path) -> None:
    assert isinstance(_admit(report.with_name("absent.json")).exception, ConfigError)
