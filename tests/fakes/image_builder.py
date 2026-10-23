from __future__ import annotations

from knock.errors import BuildkitError
from knock.ports.image_builder import BuildRequest


class FakeImageBuilder:
    def __init__(
        self, *, fail: bool = False, fail_refs: set[str] | None = None, fail_probe: bool = False
    ) -> None:
        self._fail_refs = fail_refs or set()
        self._fail_probe = fail_probe  # fail only the builds that export nothing (probes)
        self.requests: list[BuildRequest] = []
        self.dockerfiles: list[str] = []
        self.contexts: list[dict[str, str]] = []
        self._fail = fail

    def build_and_push(self, request: BuildRequest) -> None:
        if self._fail or request.image_ref in self._fail_refs:
            raise BuildkitError("fake builder configured to fail")
        if self._fail_probe and not request.push:
            raise BuildkitError("fake builder: probe failed")
        self.requests.append(request)
        self.dockerfiles.append(request.dockerfile_path.read_text())
        self.contexts.append(
            {p.name: p.read_text() for p in request.context_dir.iterdir() if p.is_file()}
        )
