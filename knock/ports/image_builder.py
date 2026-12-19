"""OCI image builder port (BuildKit in production)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class BuildRequest:
    dockerfile_path: Path
    context_dir: Path
    image_ref: str
    build_args: dict[str, str] = field(default_factory=dict)
    # every platform to build into one index (empty: the builder's own platform)
    platforms: tuple[str, ...] = ()
    provenance: bool = False  # enable BuildKit's native SLSA provenance attestation
    tls_verify: bool = True  # False => push over plain HTTP (registry.insecure=true)
    # False => build and discard: no output anywhere. The rebuild probe builds FROM a pushed
    # digest and runs one command; what it proves is the exit status, never an image.
    push: bool = True
    # True => push the result by digest only: `image_ref` names the repository, no tag is
    # written, and build_and_push returns the pushed digest. The caller then publishes
    # the tag itself, once the image is probed and stamped (#378).
    by_digest: bool = False


class ImageBuilderPort(Protocol):
    def build_and_push(self, request: BuildRequest) -> str | None:
        """Build, and push unless `push` is False.

        Returns the pushed manifest digest when `by_digest` is set, None otherwise.
        """
        ...
