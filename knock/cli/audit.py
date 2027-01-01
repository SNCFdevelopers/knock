"""The `knock audit` command — coverage-gap report (roadmap ④)."""

from __future__ import annotations

import sys
from typing import Annotated

import structlog
import typer

from knock.cli._di import build_container
from knock.logging import configure
from knock.use_cases.audit import CoverageReport, audit_coverage, audit_exit_code


def audit(
    registry_name: Annotated[
        str | None,
        typer.Option("--registry", help="Bound the walk to one registry from the roster."),
    ] = None,
    fail_on_uncovered: Annotated[
        bool,
        typer.Option(
            "--fail-on-uncovered",
            help="Exit non-zero if any image lacks the stamp, or if there is nothing to "
            "audit (CI gate).",
        ),
    ] = False,
    signed: Annotated[
        bool,
        typer.Option(
            "--signed", help="Also probe each stamped image for a signed attestation referrer."
        ),
    ] = False,
    fail_on_unsigned: Annotated[
        bool,
        typer.Option(
            "--fail-on-unsigned",
            help="Exit non-zero if any stamped image is unsigned, or if there is nothing to "
            "audit (implies --signed).",
        ),
    ] = False,
    sbom: Annotated[
        bool,
        typer.Option("--sbom", help="Also probe each stamped image for a package SBOM referrer."),
    ] = False,
    in_place: Annotated[
        bool,
        typer.Option(
            "--in-place",
            help="Also check whether each unstamped image was admitted in place (`knock admit`), "
            "and do not count it as a gap. Verifies the signature: needs KNOCK_ATTEST_SIGNER.",
        ),
    ] = False,
    limit: Annotated[
        int | None,
        typer.Option(
            "--limit",
            min=1,
            help="Stop after N images per shard — bounded smoke-check / walk benchmark over a "
            "slice. Not allowed with a --fail-on gate.",
        ),
    ] = None,
    concurrency: Annotated[
        int | None,
        typer.Option(
            "--concurrency",
            "-j",
            min=1,
            help="Max parallel reads (overrides KNOCK_MAX_CONCURRENCY; 1 = sequential).",
        ),
    ] = None,
    shard_index: Annotated[
        int | None,
        typer.Option(
            "--shard-index",
            min=0,
            help="This shard's 0-based index, required with --shard-count above 1 (pass "
            "$JOB_COMPLETION_INDEX in an Indexed Job).",
        ),
    ] = None,
    shard_count: Annotated[
        int,
        typer.Option("--shard-count", min=1, help="Total shards N (1 = audit every repository)."),
    ] = 1,
    repository: Annotated[
        list[str] | None,
        typer.Option(
            "--repository",
            help="Audit only this repository, a path without the registry host (for example "
            "`project/app`); repeat it for several. The catalog is not read, so an account limited "
            "to one project can use it. Needs --registry when several registries are configured. "
            "Not with --repository-prefix.",
        ),
    ] = None,
    repository_prefix: Annotated[
        str | None,
        typer.Option(
            "--repository-prefix",
            help="Audit only the catalog repositories under this namespace (`project` matches "
            "`project/app`, not `project-two/app`). Reads the catalog. Not with --repository.",
        ),
    ] = None,
) -> None:
    """Walk the registry and report images that do NOT carry knock's provenance stamp.

    With KNOCK_LOG_FORMAT=json, stdout is one JSON document: `apiVersion` (knock.io/v1alpha1),
    `kind` (CoverageReport), `registries`, `counts` (images, plus `repositories` walked,
    `repositories_without_images` and `repositories_errored`), `shard` (null unless
    --shard-count), `perimeter` (null unless --repository or --repository-prefix),
    `repository_errors` (repositories whose tags could not be listed; any makes
    the exit code non-zero) and `outcomes` — one per image, with
    `image_ref`, `digest`, `covered`, `policy`, `signed` (with --signed), `sbom` and
    `sbom_formats` (with --sbom: the SBOM formats found, e.g. ["cyclonedx-json", "spdx-json"]),
    `admitted_in_place` (with --in-place) and `error`. A probe that did not run is null. Within one
    apiVersion, fields are only added; a removal, rename or change of meaning bumps it. Schema:
    docs/reference/schemas/coverage-report.
    """
    container = build_container()
    settings = container.settings
    configure(format_=settings.log_format, level=settings.log_level)
    check_signed = signed or fail_on_unsigned  # the gate implies the probe
    check_sbom = sbom
    gated = fail_on_uncovered or fail_on_unsigned
    log = structlog.get_logger("knock.audit")
    report = audit_coverage(
        registry=container.registry,
        roster=settings.registries,
        only_registry=registry_name,
        label_prefix=settings.label_prefix,
        check_signed=check_signed,
        check_sbom=check_sbom,
        check_in_place=in_place,
        attestor=container.attestor,
        limit=limit,
        max_concurrency=concurrency if concurrency is not None else settings.max_concurrency,
        shard_index=shard_index,
        shard_count=shard_count,
        repositories=repository,
        repository_prefix=repository_prefix,
        require_repositories=gated,
        on_progress=lambda images: log.info("audit_progress", images=images),
    )
    _render(
        report,
        fmt=settings.log_format,
        check_signed=check_signed,
        check_sbom=check_sbom,
        check_in_place=in_place,
    )
    raise typer.Exit(
        audit_exit_code(
            report, fail_on_uncovered=fail_on_uncovered, fail_on_unsigned=fail_on_unsigned
        )
    )


def _render(
    report: CoverageReport,
    *,
    fmt: str,
    check_signed: bool,
    check_sbom: bool,
    check_in_place: bool,
) -> None:
    if fmt == "json":
        sys.stdout.write(report.model_dump_json(by_alias=True) + "\n")
        return
    for r in report.repository_errors:
        sys.stdout.write(f"ERROR     {r.repository}  {r.error.message}\n")
    # Text: list only the gaps (uncovered, unsigned, no-sbom, read errors) and the images admitted
    # in place; summary carries totals.
    for o in report.outcomes:
        if o.error is not None:
            sys.stdout.write(f"ERROR     {o.image_ref}  {o.error.message}\n")
        elif o.admitted_in_place:
            sys.stdout.write(f"IN-PLACE  {o.image_ref}\n")
        elif not o.covered:
            sys.stdout.write(f"UNCOVERED {o.image_ref}\n")
        elif check_signed and o.signed is False:
            sys.stdout.write(f"UNSIGNED  {o.image_ref}\n")
        elif check_sbom and o.sbom is False:
            sys.stdout.write(f"NO-SBOM   {o.image_ref}\n")
    c = report.counts
    signed_part = f"signed={c.signed} unsigned={c.unsigned} " if check_signed else ""
    sbom_part = f"with_sbom={c.with_sbom} without_sbom={c.without_sbom} " if check_sbom else ""
    in_place_part = f"admitted_in_place={c.admitted_in_place} " if check_in_place else ""
    repos_part = (
        f" repositories={c.repositories}"
        f" repositories_without_images={c.repositories_without_images}"
    )
    if report.shard is not None:
        repos_part += f" shard={report.shard.index}/{report.shard.count}"
    if report.perimeter is not None:
        if report.perimeter.repositories is not None:
            repos_part += f" perimeter=repositories({len(report.perimeter.repositories)})"
        else:
            repos_part += f" perimeter=prefix({report.perimeter.repository_prefix})"
    if c.repositories_errored:
        repos_part += f" repositories_errored={c.repositories_errored}"
    sys.stdout.write(
        f"\naudit  scanned={c.scanned} covered={c.covered} "
        f"uncovered={c.uncovered} {in_place_part}{signed_part}{sbom_part}"
        f"errored={c.errored}{repos_part}\n"
    )
