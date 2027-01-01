"""The `knock sign-verdicts --rejudgments <file> --out <file>` command."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from knock.cli._di import build_container
from knock.domain.rejudgment import Rejudgments
from knock.errors import ConfigError
from knock.logging import configure
from knock.use_cases.evidence import read_report
from knock.use_cases.sign_verdicts import sign_verdicts as run


def sign_verdicts(
    rejudgments: Annotated[
        Path,
        typer.Option(
            "--rejudgments",
            help="A Rejudgments file: each placed digest, its regis report, PASSED or FAILED.",
        ),
    ],
    out: Annotated[
        Path | None,
        typer.Option(
            "--out", help="Write what was done with each entry here (SignedVerdicts JSON)."
        ),
    ] = None,
    concurrency: Annotated[
        int | None,
        typer.Option(
            "--concurrency",
            "-j",
            min=1,
            help="Max parallel entries (overrides KNOCK_MAX_CONCURRENCY; 1 = sequential).",
        ),
    ] = None,
) -> None:
    """Sign the verdict of a re-judgment on images already placed, PASSED or FAILED.

    The report each verdict rests on is signed with it. A result that its
    report does not conclude is refused, and so is PASSED on an image that was not admitted.
    Nothing is copied, tagged or stamped, and the image itself is not signed."""
    container = build_container()
    settings = container.settings
    configure(format_=settings.log_format, level=settings.log_level)
    try:
        doc = Rejudgments.model_validate_json(rejudgments.read_text())
    except (OSError, ValidationError) as exc:
        raise ConfigError(f"--rejudgments {rejudgments}: {exc}") from exc
    done = run(
        doc,
        reports={
            e.key: read_report(e.evidence.report, base=rejudgments.parent) for e in doc.entries
        },
        registry=container.registry,
        attestor=container.attestor,
        clock=container.clock,
        roster=settings.registries,
        builder_id=settings.attest_builder_id,
        max_concurrency=concurrency if concurrency is not None else settings.max_concurrency,
    )
    if out is not None:
        out.write_text(done.document.model_dump_json(by_alias=True, exclude_none=True) + "\n")
    for v in done.document.entries:
        why = f"  {v.message}" if v.message else ""
        sys.stdout.write(f"{v.status:<10}{v.result}  {v.destination}@{v.digest}{why}\n")
    raise typer.Exit(done.exit_code)
