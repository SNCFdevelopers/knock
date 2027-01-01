"""subprocess wrapper around buildctl (BuildKit) for OCI image build and push."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from knock.errors import BuildkitError
from knock.ports.image_builder import BuildRequest


class BuildkitAdapter:
    def __init__(self, binary: str | None = None) -> None:
        # Lazy resolution: only validate if an explicit binary is provided.
        # PATH resolution happens on the first call (lazy) so that constructing
        # the Container is not blocked in environments without buildctl.
        if binary is not None:
            if not Path(binary).is_file():
                raise BuildkitError(f"buildctl binary not found: {binary}")
            self._bin: str | None = binary
        else:
            self._bin = None

    def _resolve(self) -> str:
        if self._bin is not None:
            return self._bin
        resolved = shutil.which("buildctl")
        if not resolved:
            raise BuildkitError("buildctl binary not found in PATH")
        self._bin = resolved
        return self._bin

    def build_and_push(self, request: BuildRequest) -> str | None:
        # oci-mediatypes=true: push an OCI image manifest, not buildkit's default Docker
        # schema2 — OCI-native registries (e.g. Zot) reject the latter with HTTP 415.
        output = f"--output=type=image,name={request.image_ref},push=true,oci-mediatypes=true"
        if not request.tls_verify:
            # Plain-HTTP registry: tell BuildKit's pusher to skip TLS, mirroring
            # regctl's `--tls disabled`. Without it the push speaks HTTPS to an
            # HTTP registry and fails ("server gave HTTP response to HTTPS client").
            output += ",registry.insecure=true"
        if request.by_digest:
            # Push the manifest under its digest only: no tag is written, so nothing names
            # the image until knock publishes the tag after the probe and the stamp (#378).
            output += ",push-by-digest=true"
        args = [
            "build",
            "--frontend=dockerfile.v0",
            f"--local=context={request.context_dir}",
            f"--local=dockerfile={request.dockerfile_path.parent}",
            f"--opt=filename={request.dockerfile_path.name}",
        ]
        if request.push:
            args.append(output)
        # else: no --output at all, so buildctl solves the graph (every platform, every RUN)
        # and exports nothing; a non-zero RUN still fails the solve.
        if request.platforms:
            # One build, one index: the dockerfile frontend builds each platform and
            # pushes them under a single manifest list, in this order.
            args.append(f"--opt=platform={','.join(request.platforms)}")
        if request.provenance:
            # BuildKit emits + attaches its own slsa.dev/provenance/v1 referrer at push;
            # knock only enables it (mode=max captures the full build trace).
            args.append("--opt=attest:provenance=mode=max")
        for k, v in sorted(request.build_args.items()):
            args.append(f"--opt=build-arg:{k}={v}")
        if request.push and request.by_digest:
            with tempfile.TemporaryDirectory(prefix="knock-buildctl-") as tmp:
                metadata = Path(tmp) / "metadata.json"
                self._run([*args, f"--metadata-file={metadata}"])
                return _pushed_digest(metadata)
        self._run(args)
        return None

    def _run(self, args: list[str]) -> None:
        try:
            r = subprocess.run(  # noqa: S603
                [self._resolve(), *args],
                check=False,
                capture_output=True,
                text=True,
                timeout=1800,
                env=_without_telemetry(),
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise BuildkitError(str(e)) from e
        if r.returncode != 0:
            raise BuildkitError(f"buildctl {' '.join(args)} failed: {r.stderr.strip()}")


def _without_telemetry() -> dict[str, str]:
    """buildctl reads the OpenTelemetry variables too. It would send its command line and the text
    of its errors, and it refuses to build when it does not know the protocol they name."""
    return {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("OTEL_") and k not in ("TRACEPARENT", "TRACESTATE")
    }


def _pushed_digest(metadata: Path) -> str:
    """Read the pushed manifest digest from buildctl's --metadata-file."""
    try:
        digest = json.loads(metadata.read_text()).get("containerimage.digest")
    except (OSError, ValueError, AttributeError) as e:
        raise BuildkitError(f"buildctl metadata unreadable: {e}") from e
    if not isinstance(digest, str) or not digest.startswith("sha256:"):
        raise BuildkitError(f"buildctl metadata has no pushed digest: {digest!r}")
    return digest
