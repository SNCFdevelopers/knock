"""subprocess wrapper around cosign: signs an in-toto attestation (DSSE) and
attaches it as an OCI referrer to the subject digest, and signs the image itself
at admission (`cosign sign`).

Fail-fast like regctl/buildctl (AGENTS.md: no retry logic in adapters —
cosign handles its own network retries internally). The trust model
(keyless | kms | key) is a *configuration* of the same port.
"""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from knock.config import AttestSettings, RegistryConfig, TrustedSigner, match_registry_by_host
from knock.domain.attestation import build_signing_config
from knock.errors import CosignError
from knock.ports.attestor import AttestationRef

_DIGEST_RE = re.compile(r"sha256:[0-9a-f]{64}(?![0-9a-f])")


class CosignAdapter:
    def __init__(
        self,
        config: AttestSettings,
        binary: str | None = None,
        roster: dict[str, RegistryConfig] | None = None,
    ) -> None:
        self._config = config
        self._roster = roster or {}
        # Lazy resolution (cf. buildkit/regctl): does not block Container construction
        # in environments where cosign is not installed.
        if binary is not None:
            if not Path(binary).is_file():
                raise CosignError(f"cosign binary not found: {binary}")
            self._bin: str | None = binary
        else:
            self._bin = None

    def _resolve(self) -> str:
        if self._bin is not None:
            return self._bin
        resolved = shutil.which("cosign")
        if not resolved:
            raise CosignError("cosign binary not found in PATH")
        self._bin = resolved
        return self._bin

    def _key_args(self) -> list[str]:
        # A key reference is NOT a "service URL", so it stays a flag (kms/key).
        # keyless emits no --key: the identity comes from the signing-config / ambient OIDC.
        cfg = self._config
        if cfg.signer in ("kms", "key"):
            return ["--key", cfg.key_ref]
        return []

    def _trust_args(self) -> list[str]:
        # A private Sigstore without a TUF mirror: cosign checks each signature and log
        # entry against this root, or against the public one and fails.
        root = self._config.trusted_root
        return ["--trusted-root", root] if root else []

    def _registry_env(self, subject_ref: str, tmp: str) -> dict[str, str] | None:
        """Hand cosign the roster's credentials for the subject's registry, if any.

        Written as a Docker config in the call's temporary directory, read by cosign only
        through DOCKER_CONFIG; without roster credentials cosign keeps its ambient config.
        """
        match = match_registry_by_host(subject_ref, self._roster)
        if match is None:
            return None
        cfg = match[1]
        if cfg.username is None or cfg.password is None:
            return None
        token = f"{cfg.username}:{cfg.password.get_secret_value()}".encode()
        config_dir = Path(tmp) / "docker"
        config_dir.mkdir(mode=0o700)
        config_file = config_dir / "config.json"
        config_file.write_text(
            json.dumps({"auths": {cfg.registry_host: {"auth": base64.b64encode(token).decode()}}})
        )
        config_file.chmod(0o600)
        return {**os.environ, "DOCKER_CONFIG": str(config_dir)}

    def _registry_args(self, subject_ref: str) -> list[str]:
        # The roster's tls_verify is the single source of truth, as for regctl/BuildKit:
        # `false` means plain HTTP, so cosign must both allow HTTP and skip TLS checks.
        match = match_registry_by_host(subject_ref, self._roster)
        if match is None or match[1].tls_verify:
            return []
        return ["--allow-insecure-registry", "--allow-http-registry"]

    def _run(
        self, args: list[str], env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        try:
            return subprocess.run(  # noqa: S603
                [self._resolve(), *args],
                check=False,
                capture_output=True,
                text=True,
                timeout=300,
                env=env,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise CosignError(str(e)) from e

    def _write_signing_config(self, tmp: str) -> Path:
        cfg = self._config
        path = Path(tmp) / "signing-config.json"
        path.write_text(
            json.dumps(
                build_signing_config(
                    fulcio_url=cfg.fulcio_url,
                    rekor_url=cfg.rekor_url,
                    operator=cfg.builder_id or "knock",
                    keyless=cfg.signer == "keyless",
                    public_sigstore=cfg.public_sigstore,
                    rekor_api_version=cfg.rekor_api_version,
                    tsa_url=cfg.tsa_url,
                ),
                sort_keys=True,
            )
        )
        return path

    def attest(self, subject_ref: str, statement: dict[str, Any]) -> AttestationRef:
        predicate_type = str(statement.get("predicateType", ""))
        predicate = statement.get("predicate", {})
        with tempfile.TemporaryDirectory(prefix="knock-attest-") as tmp:
            pred_path = Path(tmp) / "predicate.json"
            pred_path.write_text(json.dumps(predicate, sort_keys=True))
            r = self._run(
                [
                    "attest",
                    "--yes",
                    "--type",
                    predicate_type,
                    "--predicate",
                    str(pred_path),
                    *self._key_args(),
                    *self._trust_args(),
                    *self._registry_args(subject_ref),
                    "--signing-config",
                    str(self._write_signing_config(tmp)),
                    subject_ref,
                ],
                env=self._registry_env(subject_ref, tmp),
            )
        if r.returncode != 0:
            raise CosignError(f"cosign attest failed: {r.stderr.strip()}")
        m = _DIGEST_RE.search(r.stderr) or _DIGEST_RE.search(r.stdout)
        return AttestationRef(
            predicate_type=predicate_type,
            referrer_digest=m.group(0) if m else "",
        )

    def sign(self, subject_ref: str) -> None:
        # The image signature — admission. Same signer, signing-config and TLS handling as
        # attest; only the payload differs (cosign's simple-signing claim, no predicate).
        with tempfile.TemporaryDirectory(prefix="knock-sign-") as tmp:
            r = self._run(
                [
                    "sign",
                    "--yes",
                    *self._key_args(),
                    *self._trust_args(),
                    *self._registry_args(subject_ref),
                    "--signing-config",
                    str(self._write_signing_config(tmp)),
                    subject_ref,
                ],
                env=self._registry_env(subject_ref, tmp),
            )
        if r.returncode != 0:
            raise CosignError(f"cosign sign failed: {r.stderr.strip()}")

    def _verify_key(self, tmp: str) -> str:
        """The key cosign verifies with: the reference itself, except for a private key FILE.

        cosign refuses a private key for verification, so its public half is derived into
        the call's temporary directory. A KMS URI, a public key file, or a path knock cannot
        read is passed through for cosign to judge.
        """
        cfg = self._config
        if cfg.signer != "key":
            return cfg.key_ref
        try:
            first_line = Path(cfg.key_ref).read_text().lstrip().partition("\n")[0]
        except (OSError, UnicodeDecodeError):
            return cfg.key_ref
        if "PRIVATE KEY" not in first_line:
            return cfg.key_ref
        r = self._run(["public-key", "--key", cfg.key_ref])
        if r.returncode != 0 or not r.stdout.strip():
            # A broken key is a fault, not an absence of attestations.
            raise CosignError(f"cosign could not derive the public key: {r.stderr.strip()}")
        pub = Path(tmp) / "verify.pub"
        pub.write_text(r.stdout)
        return str(pub)

    def _verify_args(self, tmp: str) -> list[str]:
        cfg = self._config
        if cfg.signer in ("kms", "key"):
            # Key/KMS signatures carry no Rekor entry -> skip the tlog check (kargo §9.1 #1).
            return ["--key", self._verify_key(tmp), "--insecure-ignore-tlog=true"]
        return [
            "--certificate-identity-regexp",
            cfg.verify_identity,
            "--certificate-oidc-issuer",
            cfg.verify_oidc_issuer,
            *self._trust_args(),
        ]

    def _signer_args(self, signer: TrustedSigner) -> list[str]:
        """Verify as another configured signer, by its public key or its identity."""
        if signer.key:
            return ["--key", signer.key, "--insecure-ignore-tlog=true"]
        return [
            "--certificate-identity-regexp",
            signer.identity or "",
            "--certificate-oidc-issuer",
            signer.oidc_issuer or "",
            *self._trust_args(),
        ]

    def _verify_attestation(
        self, subject_ref: str, predicate_type: str, signer: TrustedSigner | None = None
    ) -> subprocess.CompletedProcess[str]:
        """`signer=None`: this adapter's own signer."""
        with tempfile.TemporaryDirectory(prefix="knock-verify-") as tmp:
            return self._run(
                [
                    "verify-attestation",
                    "--type",
                    predicate_type,
                    *(self._signer_args(signer) if signer else self._verify_args(tmp)),
                    *self._registry_args(subject_ref),
                    subject_ref,
                ],
                env=self._registry_env(subject_ref, tmp),
            )

    def predicates(self, subject_ref: str, predicate_type: str) -> list[dict[str, Any]]:
        r = self._verify_attestation(subject_ref, predicate_type)
        if r.returncode != 0:
            return []
        return _parse_predicates(r.stdout)

    def trusted_predicates(self, subject_ref: str, predicate_type: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        admission = self._config.admission_signer
        for signer in (None, *([admission] if admission else []), *self._config.verdict_signers):
            r = self._verify_attestation(subject_ref, predicate_type, signer)
            if r.returncode == 0:
                out += _parse_predicates(r.stdout)
            elif not any(said in r.stderr for said in _NOTHING_VERIFIED):
                # A missing key or a registry fault: this signer may have refused the image.
                raise CosignError(f"cosign verify-attestation failed: {r.stderr.strip()}")
        return out

    def has_attestation(self, subject_ref: str, predicate_type: str) -> bool:
        # cosign prints one DSSE envelope per verified attestation.
        r = self._verify_attestation(subject_ref, predicate_type)
        return r.returncode == 0 and any(_is_envelope(ln) for ln in r.stdout.splitlines())

    def verify_signature(self, subject_ref: str) -> bool:
        # Who judges again is not who admits: a verdict signer never counts here.
        admission = self._config.admission_signer
        with tempfile.TemporaryDirectory(prefix="knock-verify-") as tmp:
            r = self._run(
                [
                    "verify",
                    *(self._signer_args(admission) if admission else self._verify_args(tmp)),
                    *self._registry_args(subject_ref),
                    subject_ref,
                ],
                env=self._registry_env(subject_ref, tmp),
            )
        if r.returncode != 0 and not any(said in r.stderr for said in _NO_SIGNATURE):
            # A missing key or a registry fault says nothing of whether the image was admitted.
            raise CosignError(f"cosign verify failed: {r.stderr.strip()}")
        return r.returncode == 0 and _has_image_signature_claim(r.stdout)


# How cosign v3 says that it read the attestations and that none is the signer's, or none has the
# type. Checked against v3.1.3; any other failure leaves the question open.
_NOTHING_VERIFIED = (
    "no matching attestations",
    "none of the attestations matched the predicate type",
)

# The same for `cosign verify`: nothing on the image, or nothing by this signer.
_NO_SIGNATURE = ("no signatures found", "no matching signatures", "no matching attestations")

# cosign v3 `verify` also accepts an attestation-only image (both are sigstore bundles);
# only the claim type tells an image signature from an attestation.
IMAGE_SIGNATURE_CLAIM_TYPE = "https://sigstore.dev/cosign/sign/v1"


def _has_image_signature_claim(stdout: str) -> bool:
    for line in stdout.splitlines():
        try:
            claims = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(claims, list) and any(
            isinstance(c, dict)
            and isinstance(c.get("critical"), dict)
            and c["critical"].get("type") == IMAGE_SIGNATURE_CLAIM_TYPE
            for c in claims
        ):
            return True
    return False


def _is_envelope(line: str) -> bool:
    try:
        return "payload" in json.loads(line)
    except (TypeError, ValueError):
        return False


def _parse_predicates(stdout: str) -> list[dict[str, Any]]:
    """Decode cosign verify-attestation DSSE lines to raw predicates; drop anything malformed."""
    out: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        try:
            statement = json.loads(base64.b64decode(json.loads(line)["payload"]))
        except (KeyError, TypeError, ValueError, binascii.Error):
            continue
        pred = statement.get("predicate") if isinstance(statement, dict) else None
        if isinstance(pred, dict):
            out.append(pred)
    return out
