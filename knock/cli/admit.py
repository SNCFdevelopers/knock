"""The `knock admit <image@digest> --report <file>` command."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated

import typer

from knock.cli._di import build_container
from knock.errors import ConfigError
from knock.logging import configure
from knock.use_cases.admit import admit_in_place
from knock.use_cases.evidence import read_report


def admit(
    image_ref: Annotated[
        str, typer.Argument(help="The image, by digest: registry/repository@sha256:…, no tag.")
    ],
    report: Annotated[
        Path, typer.Option("--report", help="The regis report that judged this digest.")
    ],
) -> None:
    """Admit an image already in the registry where it is, without copying it.

    The report, the verdict and the image are signed on that same digest. Nothing is copied, tagged
    or stamped, and a signed statement says that knock did not place the image. The repository must
    be declared in KNOCK_ADMIT_IN_PLACE, and the report must conclude `accepted`."""
    container = build_container()
    settings = container.settings
    configure(format_=settings.log_format, level=settings.log_level)
    if settings.attest_admission_signer is not None:
        raise ConfigError(
            "KNOCK_ATTEST_ADMISSION_SIGNER says that another key admits: run knock admit with "
            "that key as KNOCK_ATTEST_SIGNER"
        )
    status = admit_in_place(
        image_ref,
        report=read_report(str(report), base=Path()),
        declared=settings.admit_in_place,
        registry=container.registry,
        attestor=container.attestor,
        now=container.clock.now(),
        roster=settings.registries,
        label_prefix=settings.label_prefix,
        builder_id=settings.attest_builder_id,
    )
    sys.stdout.write(f"{status}  {image_ref}\n")
