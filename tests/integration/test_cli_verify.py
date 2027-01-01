from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from typer.testing import CliRunner

from knock.cli.main import app
from knock.config import Settings
from knock.errors import ConfigError, exit_code_for
from tests.fakes.attestor import FakeAttestor
from tests.fakes.clock import FakeClock
from tests.fakes.registry import FakeRegistryPort

runner = CliRunner()


def test_verify_in_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "verify" in result.stdout


def test_verify_bad_require_is_config_error_mapped_to_exit_3(monkeypatch):
    monkeypatch.setenv("KNOCK_ATTEST_SIGNER", "key")
    monkeypatch.setenv("KNOCK_ATTEST_KEY_REF", "/tmp/cosign.pub")
    result = runner.invoke(app, ["verify", "reg/app@sha256:" + "a" * 64, "--require", "bogus"])
    # CliRunner bypasses main._run's exception->exit-code mapping, so the ConfigError
    # surfaces as result.exception. Assert the real product contract directly: the command
    # raises ConfigError and the entry-point wrapper maps it to exit 3.
    assert isinstance(result.exception, ConfigError)
    assert exit_code_for(result.exception) == 3


# --- what `knock verify` checks when nobody says what to check (ADR 0076) ---

REF = "reg.example/app@sha256:" + "a" * 64
NOW = datetime(2027, 1, 1, 12, 0, 0, tzinfo=UTC)


def _vsa(result: str, *, signed_at: str) -> dict[str, Any]:
    return {
        "predicateType": "https://slsa.dev/verification_summary/v1",
        "predicate": {
            "resourceUri": f"oci://{REF}",
            "timeVerified": "2027-01-01T08:00:00Z",
            "timestamp": signed_at,
            "verificationResult": result,
            "inputAttestations": [{"name": "https://regis.dev/predicate/report/v1"}],
        },
    }


ADMISSION_PASSED = _vsa("PASSED", signed_at="2027-01-01T09:00:00Z")
ORCHESTRATOR_PASSED = _vsa("PASSED", signed_at="2027-01-01T11:00:00Z")
ORCHESTRATOR_FAILED = _vsa("FAILED", signed_at="2027-01-01T11:00:00Z")


def _verify(monkeypatch, attestor: FakeAttestor | None, *options: str):
    container = SimpleNamespace(
        settings=Settings(),
        registry=FakeRegistryPort(annotations={REF: {}}, digests={REF: "sha256:" + "a" * 64}),
        attestor=attestor,
        clock=FakeClock(NOW),
    )
    monkeypatch.setattr("knock.cli.verify.build_container", lambda: container)
    return runner.invoke(app, ["verify", REF, *options])


def test_an_admitted_image_whose_verdict_holds_passes(monkeypatch):
    attestor = FakeAttestor(image_signed=True, statements={REF: [ADMISSION_PASSED]})
    result = _verify(monkeypatch, attestor)
    assert result.exit_code == 0
    assert "✓ verdict" in result.stdout
    assert "✓ image-signature" in result.stdout


def test_a_passed_from_the_orchestrator_does_not_admit_an_image(monkeypatch):
    attestor = FakeAttestor(image_signed=False, others={REF: [ORCHESTRATOR_PASSED]})
    result = _verify(monkeypatch, attestor)
    assert result.exit_code == 1
    assert "✓ verdict" in result.stdout
    assert "✗ image-signature" in result.stdout


def test_an_admitted_image_whose_last_verdict_is_failed_is_refused(monkeypatch):
    attestor = FakeAttestor(
        image_signed=True,
        statements={REF: [ADMISSION_PASSED]},
        others={REF: [ORCHESTRATOR_FAILED]},
    )
    result = _verify(monkeypatch, attestor)
    assert result.exit_code == 1
    assert "✗ verdict: verdict FAILED" in result.stdout
    assert "✓ image-signature" in result.stdout


def test_the_verdict_alone_can_still_be_asked_for(monkeypatch):
    attestor = FakeAttestor(image_signed=False, others={REF: [ORCHESTRATOR_PASSED]})
    result = _verify(monkeypatch, attestor, "--require", "verdict")
    assert result.exit_code == 0
    assert "image-signature" not in result.stdout


def test_without_a_signer_the_default_names_both_checks(monkeypatch):
    result = _verify(monkeypatch, None)
    assert isinstance(result.exception, ConfigError)
    assert "image-signature,verdict" in str(result.exception)


# --- the repository a verdict names (#439) ---


def _copied_from(repository: str) -> FakeAttestor:
    vsa = _vsa("PASSED", signed_at="2027-01-01T09:00:00Z")
    vsa["predicate"]["resourceUri"] = f"oci://{repository}@sha256:{'a' * 64}"
    return FakeAttestor(image_signed=True, statements={REF: [vsa]})


def test_an_admitted_image_copied_under_another_name_is_refused(monkeypatch):
    result = _verify(monkeypatch, _copied_from("reg.example/redis"))
    assert result.exit_code == 1
    assert "✗ verdict: verdict names reg.example/redis, not reg.example/app" in result.stdout
    assert "✓ image-signature" in result.stdout


def test_a_replica_passes_once_its_prefix_is_declared(monkeypatch):
    replicated = _copied_from("origin.example/prod/app")
    assert _verify(monkeypatch, replicated).exit_code == 1
    monkeypatch.setenv(
        "KNOCK_VERIFY_REMAP_IDENTITY",
        '[{"prefix": "reg.example", "signed_prefix": "origin.example/prod"}]',
    )
    assert _verify(monkeypatch, replicated).exit_code == 0
    # A declared prefix does not let one image pass for another.
    assert _verify(monkeypatch, _copied_from("origin.example/prod/redis")).exit_code == 1
