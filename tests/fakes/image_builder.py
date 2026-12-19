from __future__ import annotations

import hashlib

from knock.errors import BuildkitError
from knock.ports.image_builder import BuildRequest


class FakeImageBuilder:
    def __init__(
        self,
        *,
        fail: bool = False,
        fail_refs: set[str] | None = None,
        fail_sources: set[str] | None = None,
        fail_probe: bool = False,
    ) -> None:
        self._fail_refs = fail_refs or set()
        # fail the builds whose Dockerfile names one of these source refs: a push by
        # digest names only the repository, so this is how a test picks one tag's build
        self._fail_sources = fail_sources or set()
        self._fail_probe = fail_probe  # fail only the builds that export nothing (probes)
        self.requests: list[BuildRequest] = []
        self.dockerfiles: list[str] = []
        self.contexts: list[dict[str, str]] = []
        self._fail = fail
        self.pushed: list[str] = []  # repo@digest of each push by digest, in order

    def build_and_push(self, request: BuildRequest) -> str | None:
        if self._fail or request.image_ref in self._fail_refs:
            raise BuildkitError("fake builder configured to fail")
        dockerfile = request.dockerfile_path.read_text()
        if any(src in dockerfile for src in self._fail_sources):
            raise BuildkitError("fake builder configured to fail this source")
        if self._fail_probe and not request.push:
            raise BuildkitError("fake builder: probe failed")
        self.requests.append(request)
        self.dockerfiles.append(request.dockerfile_path.read_text())
        self.contexts.append(
            {p.name: p.read_text() for p in request.context_dir.iterdir() if p.is_file()}
        )
        if not (request.push and request.by_digest):
            return None
        # deterministic synthetic digest, distinct per repository and Dockerfile
        seed = f"{request.image_ref}\n{self.dockerfiles[-1]}".encode()
        digest = f"sha256:{hashlib.sha256(seed).hexdigest()}"
        self.pushed.append(f"{request.image_ref}@{digest}")
        return digest
