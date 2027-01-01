from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from knock.cli.main import app
from knock.domain.admission_report import REPORT_PREDICATE_TYPE
from knock.domain.verdict import VSA_PREDICATE_TYPE
from knock.errors import ConfigError

D = "sha256:" + "a" * 64
REPORT = {
    "request": {"digest": D, "timestamp": "2026-12-30T12:00:00+00:00"},
    "playbooks": [{"ruleset_hash": "sha256:" + "f" * 64, "conclusion": "refused"}],
}
ENTRY = {
    "destination": "harbor.corp/lib/redis",
    "digest": D,
    "result": "FAILED",
    "evidence": {"report": "reports/r.json"},
}


NOT_ADMITTED = "the image carries no admission signature: only an admission can accept it"


def _invoke(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, doc: object, conclusion: str = "refused"
):
    playbook = {**REPORT["playbooks"][0], "conclusion": conclusion}
    monkeypatch.setenv("KNOCK_ATTEST_SIGNER", "key")
    monkeypatch.setenv("KNOCK_ATTEST_KEY_REF", "/keys/judge.pub")
    monkeypatch.setenv("FAKE_COSIGN_VERIFY_SCENARIO", "none")
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "r.json").write_text(json.dumps({**REPORT, "playbooks": [playbook]}))
    (tmp_path / "in.json").write_text(json.dumps(doc))
    args = ["--rejudgments", str(tmp_path / "in.json"), "--out", str(tmp_path / "out.json")]
    return CliRunner().invoke(app, ["sign-verdicts", *args])


def test_signs_and_writes_what_it_did(tmp_path, monkeypatch, fake_bin_path) -> None:
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    result = _invoke(tmp_path, monkeypatch, {"entries": [ENTRY]})
    assert result.exit_code == 0, result.output
    assert json.loads((tmp_path / "out.json").read_text()) == {
        "apiVersion": "knock.io/v1alpha1",
        "kind": "SignedVerdicts",
        "entries": [
            {"destination": ENTRY["destination"], "digest": D, "result": "FAILED"}
            | {"status": "signed"}
        ],
    }
    assert result.stdout.startswith("signed")
    signing = [line for line in log.read_text().splitlines() if not line.startswith("verify")]
    assert [line.split()[:4] for line in signing] == [
        ["attest", "--yes", "--type", kind] for kind in (REPORT_PREDICATE_TYPE, VSA_PREDICATE_TYPE)
    ]


def test_says_why_a_pass_is_refused(tmp_path, monkeypatch, fake_bin_path) -> None:
    monkeypatch.setenv("FAKE_COSIGN_SIGVERIFY_SCENARIO", "none")
    doc = {"entries": [{**ENTRY, "result": "PASSED"}]}
    result = _invoke(tmp_path, monkeypatch, doc, conclusion="accepted")
    assert result.exit_code == 1
    (entry,) = json.loads((tmp_path / "out.json").read_text())["entries"]
    assert (entry["status"], entry["reason"], entry["message"]) == (
        "refused",
        "not-admitted",
        NOT_ADMITTED,
    )


def test_refuses_a_document_it_cannot_read(tmp_path, monkeypatch, fake_bin_path) -> None:
    result = _invoke(tmp_path, monkeypatch, {"entries": [{**ENTRY, "result": "maybe"}]})
    assert isinstance(result.exception, ConfigError)
    assert not (tmp_path / "out.json").exists()
