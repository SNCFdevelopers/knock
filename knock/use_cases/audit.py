"""Coverage audit (roadmap ④): catalog-walk the registry and report images that do NOT
carry knock's provenance stamp. Read-only; depends only on RegistryPort, and on AttestorPort to
tell an image admitted in place (ADR 0079) from a gap. Sharded by repository
and read in parallel, so that it can cover a registry of hundreds of thousands of images.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from knock.config import RegistryConfig, resolve_registry
from knock.domain.attestation import COSIGN_ATTESTATION_ARTIFACT_TYPE
from knock.domain.coverage import is_stamped
from knock.domain.in_place import says_in_place
from knock.domain.placement_exception import SCAI_PREDICATE_TYPE
from knock.domain.sbom import FORMAT_MEDIA_TYPES
from knock.domain.scan.refs import is_referrers_fallback_tag, pin_to_digest
from knock.domain.sharding import owns
from knock.errors import ConfigError, KnockError, exit_code_for
from knock.ports.attestor import AttestorPort
from knock.ports.registry import RegistryPort
from knock.ports.reporter import ErrorInfo
from knock.use_cases.registry_session import ensure_registry_session, walk_repo_refs

PROGRESS_EVERY = 1_000


class CoverageOutcome(BaseModel):
    image_ref: str = Field(description="The image walked, as `<registry>/<repository>:<tag>`.")
    digest: str | None = Field(
        default=None,
        description="Manifest digest — the stable join key. Null when reading the image failed.",
    )
    covered: bool = Field(default=False, description="The image carries knock's provenance stamp.")
    signed: bool | None = Field(
        default=None,
        description="A signed attestation referrer was found. Null unless `--signed` and covered.",
    )
    sbom: bool | None = Field(
        default=None,
        description="An SBOM referrer was found. Null unless `--sbom` and covered.",
    )
    sbom_formats: list[str] | None = Field(
        default=None,
        description=(
            "Sorted SBOM formats (`cyclonedx-json`, `spdx-json`) whose referrer was found; empty "
            "when none. Null unless `--sbom` and covered. `sbom` is true exactly when non-empty."
        ),
    )
    policy: str | None = Field(
        default=None,
        description="The stamped `{prefix}.policy`, when covered and the label prefix is set.",
    )
    admitted_in_place: bool | None = Field(
        default=None,
        description="knock admitted the image where it was, without placing it (`knock admit`): "
        "its signature and the statement that says so both verify. Null unless `--in-place` and "
        "not covered.",
    )
    error: ErrorInfo | None = Field(
        default=None, description="Set when reading this image failed; the probes did not run."
    )


class CoverageCounts(BaseModel):
    scanned: int = 0
    covered: int = 0
    uncovered: int = Field(
        default=0,
        description="Images without the stamp, those of `admitted_in_place` included.",
    )
    admitted_in_place: int = Field(
        default=0,
        description="Uncovered images that knock admitted in place. 0 unless `--in-place`. "
        "`--fail-on-uncovered` does not count them as gaps.",
    )
    signed: int = 0
    unsigned: int = 0
    with_sbom: int = 0
    without_sbom: int = 0
    errored: int = 0
    repositories: int = Field(
        default=0,
        description="Repositories read by this audit, those whose tags could not be listed "
        "included.",
    )
    repositories_without_images: int = Field(
        default=0,
        description="Repositories listed without error that yielded no image: no tags, unknown "
        "to the registry, or only referrers fallback tags. Alone it does not affect the exit code: "
        "only an unsharded --fail-on gate fails when no repository has an image.",
    )
    repositories_errored: int = 0


class RepositoryError(BaseModel):
    """A repository whose tags could not be listed: none of its images are in `outcomes`."""

    repository: str = Field(description="The repository, as `<registry>/<repository>`.")
    error: ErrorInfo


class AuditShard(BaseModel):
    index: int = Field(description="0-based index of this shard.")
    count: int = Field(description="Number of shards the audit was split into.")


class AuditPerimeter(BaseModel):
    """The part of the registry the caller asked to audit."""

    repositories: list[str] | None = Field(
        default=None,
        description="The repositories named with `--repository`, without the registry host. The "
        "catalog was not read.",
    )
    repository_prefix: str | None = Field(
        default=None,
        description="The `--repository-prefix`, without its trailing slash: only the "
        "repositories of that namespace were audited.",
    )


class CoverageReport(BaseModel):
    """The `knock audit` JSON report. Compatibility rule: within one `apiVersion`, only optional
    fields are added; removing, renaming, retyping or changing the meaning of a field bumps it."""

    # Same envelope convention as `ReconcilePlan` (camelCase on the wire); the rest of the report
    # stays snake_case, as it was published before the envelope existed.
    model_config = ConfigDict(populate_by_name=True)

    api_version: Literal["knock.io/v1alpha1"] = Field(
        default="knock.io/v1alpha1", alias="apiVersion"
    )
    kind: Literal["CoverageReport"] = "CoverageReport"
    registries: list[str]
    counts: CoverageCounts
    outcomes: list[CoverageOutcome]
    repository_errors: list[RepositoryError] = Field(
        default_factory=list,
        description="Repositories whose tags could not be listed. Non-empty fails the audit.",
    )
    shard: AuditShard | None = Field(
        default=None, description="Which part of the registry this report covers. Null for all."
    )
    perimeter: AuditPerimeter | None = Field(
        default=None,
        description="The repositories the audit was bounded to. Null when it walked the whole "
        "registry.",
    )


def coverage_report_json_schema() -> dict[str, Any]:
    """Published JSON Schema for the coverage report (derived, never hand-written)."""
    return CoverageReport.model_json_schema(by_alias=True)


def audit_exit_code(
    report: CoverageReport, *, fail_on_uncovered: bool, fail_on_unsigned: bool = False
) -> int:
    """Worst read-error code, image or repository, if any; else 1 when a gating tier is
    non-empty; else 0."""
    codes = [o.error.exit_code for o in report.outcomes if o.error is not None]
    codes += [r.error.exit_code for r in report.repository_errors]
    if codes:
        return max(codes)
    if fail_on_uncovered and report.counts.uncovered > report.counts.admitted_in_place:
        return 1
    if fail_on_unsigned and report.counts.unsigned > 0:
        return 1
    return 0


def _err(exc: BaseException) -> ErrorInfo:
    return ErrorInfo(type=type(exc).__name__, message=str(exc), exit_code=exit_code_for(exc))


def _classify(
    image_ref: str,
    *,
    registry: RegistryPort,
    label_prefix: str,
    check_signed: bool,
    check_sbom: bool,
    in_place_signer: AttestorPort | None,
) -> CoverageOutcome:
    try:
        digest, annotations = registry.get_annotations(image_ref)
        # Probe the digest just read, not the tag, which may move before the next call.
        subject = pin_to_digest(image_ref, digest)
        covered = is_stamped(annotations, prefix=label_prefix)
        policy = annotations.get(f"{label_prefix}.policy") if (covered and label_prefix) else None
        signed: bool | None = None
        if check_signed and covered:
            signed = bool(registry.list_referrers(subject, COSIGN_ATTESTATION_ARTIFACT_TYPE))
        sbom_formats: list[str] | None = None
        if check_sbom and covered:
            sbom_formats = sorted(
                fmt
                for fmt, mt in FORMAT_MEDIA_TYPES.items()
                if registry.list_referrers(subject, mt)
            )
        in_place: bool | None = None
        if in_place_signer is not None and not covered:
            # A bare image has no attestation to verify: one cheap read spares the others.
            in_place = (
                bool(registry.list_referrers(subject, COSIGN_ATTESTATION_ARTIFACT_TYPE))
                and in_place_signer.verify_signature(subject)
                and says_in_place(in_place_signer.trusted_predicates(subject, SCAI_PREDICATE_TYPE))
            )
        return CoverageOutcome(
            image_ref=image_ref,
            digest=digest,
            covered=covered,
            signed=signed,
            sbom=None if sbom_formats is None else bool(sbom_formats),
            sbom_formats=sbom_formats,
            policy=policy,
            admitted_in_place=in_place,
        )
    except KnockError as exc:
        return CoverageOutcome(image_ref=image_ref, error=_err(exc))


def _clean_perimeter(
    repositories: Sequence[str] | None, repository_prefix: str | None
) -> tuple[list[str] | None, str | None]:
    """Validate the perimeter the caller asked for and return it normalised: the names without
    duplicates, in the order given, and the prefix without its trailing slash."""
    if repositories is not None and repository_prefix is not None:
        raise ConfigError(
            "--repository names the repositories to audit and --repository-prefix filters the "
            "catalog: give one of them, not both"
        )
    names: list[str] | None = None
    if repositories is not None:
        names = []
        for raw in repositories:
            name = raw.strip()
            if not name or name.startswith("/") or name.endswith("/") or " " in name:
                raise ConfigError(
                    f"--repository {raw!r} is not a repository: give its path without the "
                    "registry host, for example `project/app`"
                )
            first = name.split("/", 1)[0]
            if "/" in name and ("." in first or ":" in first or first == "localhost"):
                raise ConfigError(
                    f"--repository {raw!r} starts with a registry host: give the path without it"
                )
            if name not in names:
                names.append(name)
        if not names:
            raise ConfigError("--repository needs at least one repository")
    prefix: str | None = None
    if repository_prefix is not None:
        prefix = repository_prefix.strip().strip("/")
        if not prefix:
            raise ConfigError("--repository-prefix is empty: name the namespace to audit")
    return names, prefix


def _list_images(repo_ref: str, *, registry: RegistryPort) -> list[str] | RepositoryError:
    try:
        # A `sha256-<digest>` tag is a referrer manifest stored under the referrers-tag
        # schema (registries without the referrers API), not an image — skip it.
        return [
            f"{repo_ref}:{tag}"
            for tag in registry.list_tags(repo_ref)
            if not is_referrers_fallback_tag(tag)
        ]
    except KnockError as exc:
        return RepositoryError(repository=repo_ref, error=_err(exc))


def audit_coverage(
    *,
    registry: RegistryPort,
    roster: dict[str, RegistryConfig],
    only_registry: str | None,
    label_prefix: str,
    check_signed: bool = False,
    check_sbom: bool = False,
    check_in_place: bool = False,
    attestor: AttestorPort | None = None,
    limit: int | None = None,
    max_concurrency: int = 1,
    shard_index: int | None = None,
    shard_count: int = 1,
    repositories: Sequence[str] | None = None,
    repository_prefix: str | None = None,
    require_repositories: bool = False,
    on_progress: Callable[[int], None] = lambda _images: None,
) -> CoverageReport:
    """Classify every image of the audited registries that this shard owns.

    Reads run on `max_concurrency` threads; the report keeps the walk order whatever their
    number. Each failed read is attempted twice. `require_repositories` makes an audited
    registry that lists no repository an error: a gate must not pass on nothing. It refuses
    (ConfigError, before any registry call where possible) a `limit`, no configured registry, an
    audited registry that lists no repository, and, for an unsharded audit, a registry set in
    which no image can be found.
    A `shard_count` above 1 needs a `shard_index`; with a count of 1 a missing index is 0.
    `repositories` bounds the audit to those repositories (paths without the registry host) of
    the one audited registry, and never reads its catalog: an account that may read its own
    repositories but not the catalog can audit them. `repository_prefix` instead keeps the
    catalog repositories of one namespace. The two are exclusive, and both compose with shards.
    `on_progress` receives the number of images read, every `PROGRESS_EVERY` images.
    """
    if shard_count < 1:
        raise ConfigError(f"--shard-count must be at least 1, got {shard_count}")
    if shard_index is None:
        if shard_count > 1:
            raise ConfigError(
                f"--shard-index is required with --shard-count {shard_count}: without it the "
                f"jobs would all audit the same shard and the others would never be read"
            )
        shard_index = 0
    if not 0 <= shard_index < shard_count:
        raise ConfigError(
            f"--shard-index must be between 0 and {shard_count - 1} (--shard-count is "
            f"{shard_count}), got {shard_index}"
        )
    if check_in_place and attestor is None:
        raise ConfigError("knock audit --in-place needs KNOCK_ATTEST_SIGNER configured")
    if max_concurrency < 1:
        raise ConfigError(f"--concurrency must be at least 1, got {max_concurrency}")
    names, prefix = _clean_perimeter(repositories, repository_prefix)
    if require_repositories and limit is not None:
        raise ConfigError(
            "--limit audits a sample, so it cannot be combined with a --fail-on gate: the gate "
            "would pass on the images it did not read"
        )
    if only_registry is not None:
        name, cfg = resolve_registry(only_registry, roster)
        targets = [(name, cfg)]
    else:
        targets = list(roster.items())

    if require_repositories and not targets:
        raise ConfigError(
            "no registry is configured, so a --fail-on gate would pass on nothing: "
            "set KNOCK_REGISTRIES"
        )
    if names is not None and len(targets) != 1:
        raise ConfigError(
            f"--repository names repositories of one registry, and {len(targets)} are "
            "configured: pick one with --registry"
        )
    if names is not None:
        _name, only = targets[0]
        if only.path_prefix:
            outside = [n for n in names if not n.startswith(f"{only.path_prefix}/")]
            if outside:
                raise ConfigError(
                    f"--repository {outside[0]!r} is outside the namespace "
                    f"{only.path_prefix!r} of the registry entry {_name!r}"
                )

    logged_in: set[str] = set()
    seen: set[str] = set()  # entries may overlap (`h.example` and `h.example/acme`)

    def _catalog(name: str, cfg: RegistryConfig) -> list[str]:
        if names is not None:
            # The caller named the perimeter: the catalog is not read, so an account that may
            # read its own repositories but not the catalog can audit them.
            return [f"{cfg.registry_host}/{n}" for n in names]
        try:
            repos = list(walk_repo_refs(registry, cfg))
        except KnockError:
            # A page that failed ends the catalog, and the shard with it: read it once
            # more, from the first page. The adapter itself does not retry.
            repos = list(walk_repo_refs(registry, cfg))
        if prefix is not None:
            repos = [r for r in repos if r.startswith(f"{cfg.registry_host}/{prefix}/")]
        if require_repositories and not repos:
            where = f" under the prefix {prefix!r}" if prefix is not None else ""
            raise ConfigError(
                f"registry {name!r} ({cfg.host}) lists no repository{where}: check its host, "
                "the prefix, and that its account can read the catalog"
            )
        return repos

    def _owned_repos() -> Iterator[str]:
        for name, cfg in targets:
            ensure_registry_session(registry, cfg, logged_in)
            for repo_ref in _catalog(name, cfg):
                if repo_ref in seen:
                    continue
                seen.add(repo_ref)
                if owns(repo_ref, shard_index=shard_index, shard_count=shard_count):
                    yield repo_ref

    list_images = partial(_list_images, registry=registry)
    classify = partial(
        _classify,
        registry=registry,
        label_prefix=label_prefix,
        check_signed=check_signed,
        check_sbom=check_sbom,
        in_place_signer=attestor if check_in_place else None,
    )
    repository_errors: list[RepositoryError] = []
    repositories_read = 0
    without_images = 0

    def _images(listings: Iterable[list[str] | RepositoryError]) -> Iterator[str]:
        nonlocal repositories_read, without_images
        for listing in listings:
            if isinstance(listing, RepositoryError):
                listing = list_images(listing.repository)  # second and last attempt
            repositories_read += 1
            if isinstance(listing, RepositoryError):
                repository_errors.append(listing)
            else:
                without_images += not listing
                yield from listing

    with ThreadPoolExecutor(max_workers=max_concurrency) as pool:
        try:
            if limit is None:
                # list() first: every registry session is open before a worker starts.
                refs = list(_images(pool.map(list_images, list(_owned_repos()))))
            else:
                # Lazy, so that a small sample does not list the tags of the whole registry.
                refs = list(itertools.islice(_images(map(list_images, _owned_repos())), limit))

            outcomes: list[CoverageOutcome] = []
            for done, outcome in enumerate(pool.map(classify, refs), start=1):
                outcomes.append(outcome)
                if done % PROGRESS_EVERY == 0:
                    on_progress(done)

            failed = [i for i, o in enumerate(outcomes) if o.error is not None]
            retried = pool.map(classify, [outcomes[i].image_ref for i in failed])
            for i, outcome in zip(failed, retried, strict=True):
                outcomes[i] = outcome
        except BaseException:
            # Do not wait for the queue (Ctrl-C, bug): the map iterators still reference it.
            pool.shutdown(wait=False, cancel_futures=True)
            raise

    if require_repositories and shard_count == 1 and not outcomes and not repository_errors:
        # A shard may own nothing, but a whole audit that read no image proved nothing.
        raise ConfigError(
            "the registries list repositories but no image could be found in them: check that "
            "the account can read their tags"
        )

    counts = CoverageCounts(
        scanned=len(outcomes),
        covered=sum(1 for o in outcomes if o.error is None and o.covered),
        uncovered=sum(1 for o in outcomes if o.error is None and not o.covered),
        admitted_in_place=sum(1 for o in outcomes if o.admitted_in_place),
        signed=sum(1 for o in outcomes if o.signed is True),
        unsigned=sum(1 for o in outcomes if o.signed is False),
        with_sbom=sum(1 for o in outcomes if o.sbom is True),
        without_sbom=sum(1 for o in outcomes if o.sbom is False),
        errored=sum(1 for o in outcomes if o.error is not None),
        repositories=repositories_read,
        repositories_without_images=without_images,
        repositories_errored=len(repository_errors),
    )
    return CoverageReport(
        registries=[cfg.host for _name, cfg in targets],
        shard=AuditShard(index=shard_index, count=shard_count) if shard_count > 1 else None,
        perimeter=(
            AuditPerimeter(repositories=names, repository_prefix=prefix)
            if names is not None or prefix is not None
            else None
        ),
        counts=counts,
        outcomes=outcomes,
        repository_errors=repository_errors,
    )
