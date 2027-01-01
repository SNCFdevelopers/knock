from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest

from knock.adapters.cosign_cli import CosignAdapter
from knock.config import AttestSettings
from knock.errors import CosignError

SUBJECT = "reg.example/app@sha256:" + "c" * 64
STATEMENT = {
    "_type": "https://in-toto.io/Statement/v1",
    "subject": [{"name": "reg/x:1", "digest": {"sha256": "out"}}],
    "predicateType": "https://knock.dev/predicate/transform/v1",
    "predicate": {"source": "docker.io/library/redis"},
}


def _adapter():
    return CosignAdapter(AttestSettings(signer="key", key_ref="/tmp/cosign.pub"))


DECLARATIONS = "https://regis.dev/predicate/declarations/v1"


def test_predicates_returns_each_verified_predicate_as_signed(fake_bin_path, monkeypatch):
    monkeypatch.setenv("FAKE_COSIGN_VERIFY_SCENARIO", "verified")
    pred = '{"analyzers": {"endoflife": {"product": "nodejs"}}, "attested_at": "t"}'
    monkeypatch.setenv("FAKE_COSIGN_PRED", pred)
    assert _adapter().predicates(SUBJECT, DECLARATIONS) == [
        {"analyzers": {"endoflife": {"product": "nodejs"}}, "attested_at": "t"}
    ]


@pytest.mark.parametrize("scenario", ["none", "verifyfail"])
def test_predicates_unverifiable_is_empty_list(fake_bin_path, monkeypatch, scenario):
    monkeypatch.setenv("FAKE_COSIGN_VERIFY_SCENARIO", scenario)
    assert _adapter().predicates(SUBJECT, DECLARATIONS) == []


def test_predicates_skips_a_malformed_line() -> None:
    from knock.adapters.cosign_cli import _parse_predicates

    line = '{"payload": "' + base64.b64encode(b'{"predicate": 3}').decode() + '"}'
    assert _parse_predicates("not json\n{}\n" + line + "\n") == []


def test_verify_passes_key_and_tlog_flags(fake_bin_path, tmp_path, monkeypatch):
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    monkeypatch.setenv("FAKE_COSIGN_VERIFY_SCENARIO", "verified")
    _adapter().predicates(SUBJECT, DECLARATIONS)
    argv = log.read_text()
    assert "verify-attestation" in argv
    assert "--key" in argv
    assert "--insecure-ignore-tlog=true" in argv


INSECURE = "--allow-insecure-registry --allow-http-registry"


def _roster_adapter():
    from knock.config import RegistryConfig

    return CosignAdapter(
        AttestSettings(signer="key", key_ref="/tmp/cosign.pub"),
        roster={
            "local": RegistryConfig(host="registry.local:5000", tls_verify=False),
            "corp": RegistryConfig(host="reg.example"),
        },
    )


def test_attest_and_verify_allow_http_when_roster_says_tls_verify_false(
    fake_bin_path, tmp_path, monkeypatch
):
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    subject = "registry.local:5000/app@sha256:" + "c" * 64
    adapter = _roster_adapter()
    adapter.attest(subject, {"predicateType": "https://knock.dev/p", "predicate": {}})
    adapter.predicates(subject, "https://knock.dev/p")
    attest_line, verify_line = log.read_text().splitlines()
    assert INSECURE in attest_line
    assert INSECURE in verify_line


def test_tls_or_unknown_registry_gets_no_insecure_flags(fake_bin_path, tmp_path, monkeypatch):
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    adapter = _roster_adapter()
    for subject in (SUBJECT, "other.example/app@sha256:" + "c" * 64):
        adapter.attest(subject, {"predicateType": "https://knock.dev/p", "predicate": {}})
        adapter.predicates(subject, "https://knock.dev/p")
    assert "--allow-" not in log.read_text()


def test_sign_signs_the_image_with_key_and_signing_config(fake_bin_path, tmp_path, monkeypatch):
    log = tmp_path / "cosign.log"
    scfg = tmp_path / "scfg.json"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    monkeypatch.setenv("FAKE_COSIGN_SIGNING_CONFIG", str(scfg))
    _adapter().sign(SUBJECT)
    argv = log.read_text().split()
    assert argv[0] == "sign"
    assert "--yes" in argv
    assert argv[argv.index("--key") + 1] == "/tmp/cosign.pub"
    assert argv[-1] == SUBJECT
    assert "--type" not in argv  # an image signature, not a predicate
    assert scfg.exists()  # same signing-config as attest


def test_sign_failure_raises(fake_bin_path, monkeypatch):
    import pytest

    from knock.errors import CosignError

    monkeypatch.setenv("FAKE_COSIGN_SCENARIO", "fail")
    with pytest.raises(CosignError, match="cosign sign failed"):
        _adapter().sign(SUBJECT)


def test_verify_signature_true_on_image_signature_claim(fake_bin_path, tmp_path, monkeypatch):
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    monkeypatch.setenv("FAKE_COSIGN_SIGVERIFY_SCENARIO", "signed")
    assert _adapter().verify_signature(SUBJECT) is True
    argv = log.read_text().split()
    assert argv[0] == "verify"
    assert "--insecure-ignore-tlog=true" in argv


def test_verify_signature_rejects_attestation_only_claim(fake_bin_path, monkeypatch):
    # cosign v3 `verify` exits 0 on an attestation-only image: the claim type decides.
    monkeypatch.setenv("FAKE_COSIGN_SIGVERIFY_SCENARIO", "attested-only")
    assert _adapter().verify_signature(SUBJECT) is False


def test_verify_signature_false_when_none_or_garbage(fake_bin_path, monkeypatch):
    for scenario in ("none", "garbage"):
        monkeypatch.setenv("FAKE_COSIGN_SIGVERIFY_SCENARIO", scenario)
        assert _adapter().verify_signature(SUBJECT) is False


def test_sign_and_verify_signature_allow_http_on_plain_http_registry(
    fake_bin_path, tmp_path, monkeypatch
):
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    subject = "registry.local:5000/app@sha256:" + "c" * 64
    adapter = _roster_adapter()
    adapter.sign(subject)
    adapter.verify_signature(subject)
    sign_line, verify_line = log.read_text().splitlines()
    assert INSECURE in sign_line
    assert INSECURE in verify_line


# --- verification with a file key (design decision 9 of stage-and-promote-rebuilds) ---

_KIND = "ENCRYPTED SIGSTORE PRIVATE KEY"
PRIVATE = f"-----BEGIN {_KIND}-----\nZmFrZQ==\n-----END {_KIND}-----\n"
PUBLIC = "-----BEGIN PUBLIC KEY-----\nZmFrZQ==\n-----END PUBLIC KEY-----\n"


def _key_after(line: str) -> str:
    argv = line.split()
    return argv[argv.index("--key") + 1]


def test_verify_with_a_private_key_file_derives_the_public_key(
    fake_bin_path, tmp_path, monkeypatch
):
    key = tmp_path / "cosign.key"
    key.write_text(PRIVATE)
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    adapter = CosignAdapter(AttestSettings(signer="key", key_ref=str(key)))
    assert adapter.predicates(SUBJECT, DECLARATIONS) != []
    derive, verify = log.read_text().splitlines()
    # cosign refuses a private key for verification: derive its public half first.
    assert derive.split()[0] == "public-key" and _key_after(derive) == str(key)
    assert verify.split()[0] == "verify-attestation" and _key_after(verify) != str(key)


def test_verify_signature_with_a_private_key_file_derives_the_public_key(
    fake_bin_path, tmp_path, monkeypatch
):
    key = tmp_path / "cosign.key"
    key.write_text(PRIVATE)
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    adapter = CosignAdapter(AttestSettings(signer="key", key_ref=str(key)))
    assert adapter.verify_signature(SUBJECT) is True
    derive, verify = log.read_text().splitlines()
    assert derive.split()[0] == "public-key"
    assert verify.split()[0] == "verify" and _key_after(verify) != str(key)


def test_verify_with_a_public_key_file_uses_it_as_is(fake_bin_path, tmp_path, monkeypatch):
    key = tmp_path / "cosign.pub"
    key.write_text(PUBLIC)
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    CosignAdapter(AttestSettings(signer="key", key_ref=str(key))).predicates(SUBJECT, "https://k/p")
    (verify,) = log.read_text().splitlines()
    assert _key_after(verify) == str(key)


def test_verify_with_an_unusable_private_key_is_an_error(fake_bin_path, tmp_path, monkeypatch):
    import pytest

    from knock.errors import CosignError

    key = tmp_path / "cosign.key"
    key.write_text(PRIVATE)
    monkeypatch.setenv("FAKE_COSIGN_PUBKEY_SCENARIO", "fail")
    adapter = CosignAdapter(AttestSettings(signer="key", key_ref=str(key)))
    # A broken key is a fault, not "no attestation found".
    with pytest.raises(CosignError, match="public key"):
        adapter.predicates(SUBJECT, "https://k/p")


def test_verify_with_kms_passes_the_reference_unchanged(fake_bin_path, tmp_path, monkeypatch):
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    ref = "awskms:///alias/knock"
    CosignAdapter(AttestSettings(signer="kms", key_ref=ref)).predicates(SUBJECT, "https://k/p")
    (verify,) = log.read_text().splitlines()
    assert _key_after(verify) == ref


def test_has_attestation_is_true_when_cosign_verifies_an_attestation(fake_bin_path, monkeypatch):
    monkeypatch.setenv("FAKE_COSIGN_VERIFY_SCENARIO", "verified")
    assert _adapter().has_attestation(SUBJECT, "https://knock.dev/predicate/transform/v1") is True


def test_has_attestation_is_false_when_nothing_verifies(fake_bin_path, monkeypatch):
    for scenario in ("none", "verifyfail"):
        monkeypatch.setenv("FAKE_COSIGN_VERIFY_SCENARIO", scenario)
        assert (
            _adapter().has_attestation(SUBJECT, "https://knock.dev/predicate/transform/v1") is False
        )


def test_has_attestation_does_not_read_the_predicate(fake_bin_path, monkeypatch):
    monkeypatch.setenv("FAKE_COSIGN_PRED", '{"transformed": true}')
    adapter = _adapter()
    assert adapter.has_attestation(SUBJECT, "https://knock.dev/predicate/transform/v1") is True


# --- private Sigstore (#392): trusted root, Rekor v2 + TSA, roster credentials ----------


def _capture(monkeypatch):
    """Record each cosign call's argv, env and the Docker config it was handed."""
    import subprocess as _sp

    import knock.adapters.cosign_cli as mod

    calls: list[dict] = []

    def fake_run(args, **kwargs):
        env = kwargs.get("env")
        config = None
        if env and env.get("DOCKER_CONFIG"):
            path = Path(env["DOCKER_CONFIG"]) / "config.json"
            config = json.loads(path.read_text())
        signing = None
        if "--signing-config" in args:
            signing = json.loads(Path(args[args.index("--signing-config") + 1]).read_text())
        calls.append({"args": args, "env": env, "config": config, "signing": signing})
        return _sp.CompletedProcess(args, 0, stdout="", stderr="")

    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    return calls


def test_keyless_on_a_private_sigstore_passes_the_trusted_root_and_tsa(monkeypatch):
    from knock.config import AttestSettings

    calls = _capture(monkeypatch)
    adapter = CosignAdapter(
        AttestSettings(
            signer="keyless",
            fulcio_url="https://fulcio.corp",
            rekor_url="https://rekor.corp",
            rekor_api_version=2,
            tsa_url="https://tsa.corp/api/v1/timestamp",
            trusted_root="/etc/sigstore/trusted_root.json",
            verify_identity="^knock@corp$",
            verify_oidc_issuer="https://oidc.corp",
        ),
        binary=__file__,
    )
    adapter.attest("reg.example/a@sha256:" + "a" * 64, STATEMENT)
    adapter.sign("reg.example/a@sha256:" + "a" * 64)
    adapter.predicates("reg.example/a@sha256:" + "a" * 64, DECLARATIONS)
    adapter.verify_signature("reg.example/a@sha256:" + "a" * 64)
    for call in calls:
        args = call["args"]
        assert args[args.index("--trusted-root") + 1] == "/etc/sigstore/trusted_root.json"
    signing = calls[0]["signing"]
    assert signing["rekorTlogUrls"][0]["majorApiVersion"] == 2
    assert signing["tsaUrls"][0]["url"] == "https://tsa.corp/api/v1/timestamp"
    assert signing["tsaConfig"] == {"selector": "ANY"}


def test_key_verification_never_gets_a_trusted_root(monkeypatch, tmp_path):
    from knock.config import AttestSettings

    pub = tmp_path / "cosign.pub"
    pub.write_text("-----BEGIN PUBLIC KEY-----\nZmFrZQ==\n-----END PUBLIC KEY-----\n")
    calls = _capture(monkeypatch)
    adapter = CosignAdapter(
        AttestSettings(signer="key", key_ref=str(pub), trusted_root="/root.json"),
        binary=__file__,
    )
    adapter.predicates("reg.example/a@sha256:" + "a" * 64, DECLARATIONS)
    # Key signatures carry no log entry: the tlog check is skipped, not rooted.
    assert "--trusted-root" not in calls[0]["args"]
    assert "--insecure-ignore-tlog=true" in calls[0]["args"]


def test_roster_credentials_reach_cosign_through_a_private_docker_config(monkeypatch):
    from pydantic import SecretStr

    from knock.config import AttestSettings, RegistryConfig

    calls = _capture(monkeypatch)
    adapter = CosignAdapter(
        AttestSettings(signer="key", key_ref="/keys/cosign.key"),
        binary=__file__,
        roster={
            "corp": RegistryConfig(
                host="reg.example/team", username="bot", password=SecretStr("s3cret")
            ),
            "open": RegistryConfig(host="open.example"),
        },
    )
    adapter.attest("reg.example/team/a@sha256:" + "a" * 64, STATEMENT)
    adapter.attest("open.example/a@sha256:" + "a" * 64, STATEMENT)
    adapter.attest("elsewhere.example/a@sha256:" + "a" * 64, STATEMENT)
    auth = calls[0]["config"]["auths"]
    assert list(auth) == ["reg.example"]
    assert base64.b64decode(auth["reg.example"]["auth"]) == b"bot:s3cret"
    # The Docker config lives in the call's temporary directory, gone afterwards.
    assert not Path(calls[0]["env"]["DOCKER_CONFIG"]).exists()
    # No roster credentials: cosign keeps its ambient registry config.
    assert calls[1]["env"] is None
    assert calls[2]["env"] is None


def _trusting_adapter():
    from knock.config import TrustedSigner

    return CosignAdapter(
        AttestSettings(
            signer="key",
            key_ref="/tmp/cosign.pub",
            verdict_signers=[
                TrustedSigner(key="/tmp/judge.pub"),
                TrustedSigner(identity="^https://ci/", oidc_issuer="https://issuer"),
            ],
        )
    )


def test_trusted_predicates_reads_each_configured_signer(fake_bin_path, tmp_path, monkeypatch):
    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    monkeypatch.setenv("FAKE_COSIGN_PRED", '{"a": 1}')
    assert _trusting_adapter().trusted_predicates(SUBJECT, DECLARATIONS) == [{"a": 1}] * 3
    own, key, identity = log.read_text().splitlines()
    assert "--key /tmp/cosign.pub" in own
    assert "--key /tmp/judge.pub --insecure-ignore-tlog=true" in key
    assert "--certificate-identity-regexp ^https://ci/" in identity
    assert "--certificate-oidc-issuer https://issuer" in identity and "--key" not in identity


@pytest.mark.parametrize("scenario", ["none", "other-type"])
def test_trusted_predicates_is_empty_when_no_signer_attested(fake_bin_path, monkeypatch, scenario):
    monkeypatch.setenv("FAKE_COSIGN_VERIFY_SCENARIO", scenario)
    assert _trusting_adapter().trusted_predicates(SUBJECT, DECLARATIONS) == []


def test_trusted_predicates_raises_when_a_signer_cannot_be_read(fake_bin_path, monkeypatch):
    # its verdict may overrule the others: unread is not absent
    monkeypatch.setenv("FAKE_COSIGN_VERIFY_SCENARIO", "verifyfail")
    with pytest.raises(CosignError, match="verify-attestation failed"):
        _trusting_adapter().trusted_predicates(SUBJECT, DECLARATIONS)


def test_the_admission_signer_alone_answers_for_the_image_signature(
    fake_bin_path, tmp_path, monkeypatch
):
    from knock.config import TrustedSigner

    log = tmp_path / "cosign.log"
    monkeypatch.setenv("FAKE_COSIGN_LOG", str(log))
    monkeypatch.setenv("FAKE_COSIGN_PRED", '{"a": 1}')
    adapter = CosignAdapter(
        AttestSettings(
            signer="key",
            key_ref="/tmp/judge.pub",
            admission_signer=TrustedSigner(key="/tmp/admission.pub"),
            verdict_signers=[TrustedSigner(key="/tmp/other.pub")],
        )
    )
    assert adapter.verify_signature(SUBJECT) is True
    (line,) = log.read_text().splitlines()
    assert "--key /tmp/admission.pub --insecure-ignore-tlog=true" in line
    # its lineage and verdicts are trusted without naming it twice
    assert adapter.trusted_predicates(SUBJECT, DECLARATIONS) == [{"a": 1}] * 3


def test_verify_signature_raises_when_it_cannot_tell(fake_bin_path, monkeypatch):
    # an unreadable key or registry must not read as "never admitted"
    monkeypatch.setenv("FAKE_COSIGN_SIGVERIFY_SCENARIO", "unreadable")
    with pytest.raises(CosignError, match="cosign verify failed"):
        _adapter().verify_signature(SUBJECT)
