"""The registry-sourced reconcile path: plan a mirror from upstream tags, then apply it.

Split out of `reconcile.py` so that file can be a driver over source classes rather than
one path plus a filter. The functions below are the image path exactly as it was — nothing
in them changed in the move, and any correction to one belongs in its own commit. The
`RegistryPlanner` at the end of the file is the later addition that puts them behind
`PolicyPlanner`; its method bodies are those same loops, lifted.
"""

from __future__ import annotations

import tempfile
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from knock.config import (
    CACertSource,
    PackageMirror,
    RegistryConfig,
    match_registry_by_host,
    resolve_ca_certs,
    resolve_mirror,
    resolve_registry,
)
from knock.domain.admission import AcceptedReport, JudgedReport, ReportRefusedError
from knock.domain.attestation import (
    COSIGN_ATTESTATION_ARTIFACT_TYPE,
    build_lineage_statement,
)
from knock.domain.collision import AliasTarget
from knock.domain.coverage import is_stamped
from knock.domain.declarations import (
    DECLARATIONS_PREDICATE_TYPE,
    build_declarations_statement,
    current_declarations,
    declarations_changed,
    may_carry_declarations,
)
from knock.domain.deletion_mode import DeletionMode, resolve_deletion_mode
from knock.domain.expand import ExpandedImport, VariantPlan, expand_import
from knock.domain.gate import (
    Gate,
    PlanKind,
    PlannedOperation,
    RemediationOrder,
    StagedEntry,
    behavior_altering_builds,
    staged_repository,
    stages,
)
from knock.domain.lifecycle import (
    PENDING_DELETION_ARTIFACT_TYPE,
    build_pending_deletion_annotations,
    parse_pending_mark,
)
from knock.domain.mirror_policy import (
    Archive,
    MirrorPolicy,
    RegistrySource,
    TransformStep,
)
from knock.domain.placement_exception import PlacementException
from knock.domain.policy_merge import resolve_imports
from knock.domain.reconcile import (
    MirrorArtifact,
    SourceArtifact,
    reconcile_import,
)
from knock.domain.retention import resolve_archive
from knock.domain.sbom import build_sbom_annotations, build_sbom_statement, missing_sboms
from knock.domain.scan.refs import is_referrers_fallback_tag
from knock.domain.stamp import build_stamp_annotations
from knock.domain.transforms.base import ResolvedResource, ResolvedStep, ResourceRef
from knock.domain.transforms.registry import DEFAULT_REGISTRY, step_resource_refs
from knock.domain.transforms.render import (
    SkippedStep,
    render,
    render_probe,
    transform_version,
    validate_transform_steps,
    without_set_user_on_non_root,
)
from knock.errors import (
    BuildkitError,
    ConfigError,
    InternalError,
    PlatformUnavailableError,
    ProbeFailedError,
    UnstagedBehaviorChangeError,
    exit_code_for,
)
from knock.ports.attestor import AttestorPort
from knock.ports.image_builder import BuildRequest, ImageBuilderPort
from knock.ports.registry import ImageInfo, Referrer, RegistryPort
from knock.ports.reporter import Counts, ErrorInfo, OperationEvent, OperationKind, Reporter
from knock.ports.sbom import SbomGeneratorPort
from knock.ports.tracing import NO_TRACER, SpanName, SpanPort, TracerPort, plan_failures
from knock.use_cases.publisher import LandedImage, Publisher
from knock.use_cases.registry_session import ensure_registry_session
from knock.use_cases.report import (
    Operation,
    PolicyReport,
    TargetReport,
    VariantReport,
    counts_of,
    merge_counts,
    node_status,
    trace_outcome,
)

BASE_DIGEST_KEY = "org.opencontainers.image.base.digest"
CREATED_KEY = "org.opencontainers.image.created"
_REVISION_KEY = "org.opencontainers.image.revision"


def _parse_created(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def to_source_artifact(info: ImageInfo, *, now: datetime) -> SourceArtifact:
    # Unknown created time → use `now` (conservative: treated as just-pushed, so the
    # 7-day stability window skips an update rather than churning on unknown freshness).
    revision = info.annotations.get(_REVISION_KEY) or info.config_labels.get(_REVISION_KEY)
    return SourceArtifact(
        digest=info.digest,
        pushed_at=info.created or now,
        revision=revision,
        user=info.user,
        platforms=info.platforms,
    )


def to_mirror_artifact(
    info: ImageInfo,
    *,
    transform_version_key: str | None = None,
    attested: bool = True,
    sbom_covered: bool = True,
    stamped: bool = True,
) -> MirrorArtifact | None:
    base = info.annotations.get(BASE_DIGEST_KEY)
    if base is None:
        return None
    tv = info.annotations.get(transform_version_key) if transform_version_key else None
    return MirrorArtifact(
        base_digest=base,
        transform_version=tv,
        imported_at=_parse_created(info.annotations.get(CREATED_KEY)),
        attested=attested,
        sbom_covered=sbom_covered,
        platforms=info.platforms,
        stamped=stamped,
    )


def _read_cert_file(path: str) -> str:
    try:
        return Path(path).read_text()
    except (OSError, UnicodeDecodeError) as e:
        raise ConfigError(f"cannot read CA cert file {path!r}: {e}") from e


@dataclass(frozen=True)
class _ResolvedTransform:
    resolved_steps: list[ResolvedStep]
    version: str


def _resolve_ref(
    ref: ResourceRef,
    ca_certs: dict[str, CACertSource],
    package_mirrors: dict[str, PackageMirror],
) -> ResolvedResource:
    if ref.kind == "caCert":
        ((name, src),) = resolve_ca_certs([ref.name], ca_certs)
        if src.pem is not None:
            content = src.pem
        else:
            # path is guaranteed non-None when pem is None by CACertSource._exactly_one
            assert src.path is not None
            content = _read_cert_file(src.path)
        return ResolvedResource(kind="caCert", name=name, filename=f"{name}.crt", content=content)
    if ref.kind == "packageMirror":
        m = resolve_mirror(ref.name, package_mirrors)
        return ResolvedResource(
            kind="packageMirror",
            name=ref.name,
            apt=m.apt,
            apk=m.apk,
            apt_strip_path=m.apt_strip_path,
            apk_strip_path=m.apk_strip_path,
        )
    raise InternalError(f"no resolver for resource kind {ref.kind!r}")


def _resolve_transform(
    steps: list[TransformStep],
    ca_certs: dict[str, CACertSource],
    package_mirrors: dict[str, PackageMirror],
) -> _ResolvedTransform:
    resolved_steps: list[ResolvedStep] = []
    for step in steps:
        resources = tuple(
            _resolve_ref(ref, ca_certs, package_mirrors)
            for ref in step_resource_refs(step, remediate=False)
        )
        resolved_steps.append(ResolvedStep(step=step, resources=resources))
    version = transform_version(resolved_steps)
    return _ResolvedTransform(resolved_steps=resolved_steps, version=version)


def _resolve_remediation(
    steps: list[TransformStep],
    ca_certs: dict[str, CACertSource],
    package_mirrors: dict[str, PackageMirror],
) -> list[ResolvedStep]:
    """Resolve the remediation's resources now; its epoch only exists once an order arrives."""
    resolved: list[ResolvedStep] = []
    for step in steps:
        resources = tuple(
            _resolve_ref(ref, ca_certs, package_mirrors)
            for ref in step_resource_refs(step, remediate=True)
        )
        resolved.append(ResolvedStep(step=step, resources=resources))
    return resolved


def _with_epoch(steps: list[ResolvedStep], epoch: str) -> list[ResolvedStep]:
    """The remediation steps as rendered under an order: `upgradePackages` carries its epoch."""
    return [
        ResolvedStep(
            step=TransformStep(name=rs.step.name, params={**rs.step.params, "epoch": epoch}),
            resources=rs.resources,
        )
        if rs.step.name == "upgradePackages"
        else rs
        for rs in steps
    ]


def _build_variant(
    *,
    builder: ImageBuilderPort,
    source_ref: str,
    dest_repo: str,
    resolved: _ResolvedTransform,
    platforms: tuple[str, ...],
    source_user: str = "",
    work_dir: Path | None = None,
    provenance: bool = False,
    tls_verify: bool = True,
) -> str:
    """Build the variant and push it to dest_repo by digest only; return that digest.

    No tag is written: the stamp publishes it, after the probe (#378).
    """
    # Render before touching the filesystem: an unsafe source user is refused here, with
    # nothing written and nothing built.
    rendered = render(resolved.resolved_steps, source_ref=source_ref, source_user=source_user)
    if work_dir is not None:
        work_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="knock-build-", dir=work_dir) as tmp:
        ctx = Path(tmp)
        for cf in rendered.context_files:
            (ctx / cf.path).write_text(cf.content)
        df_path = ctx / "Dockerfile"
        df_path.write_text(rendered.dockerfile)
        pushed = builder.build_and_push(
            BuildRequest(
                dockerfile_path=df_path,
                context_dir=ctx,
                image_ref=dest_repo,
                platforms=platforms,
                provenance=provenance,
                tls_verify=tls_verify,
                by_digest=True,
            )
        )
    if pushed is None:
        raise BuildkitError(f"builder returned no digest for the push to {dest_repo}")
    return pushed


def _probe_variant(
    *,
    builder: ImageBuilderPort,
    image_ref: str,
    command: list[str],
    platforms: tuple[str, ...],
    work_dir: Path | None,
    import_name: str,
    variant: str,
) -> None:
    """Run the policy's probe inside the pushed image: a build that exports nothing.

    A non-zero command fails the solve, which the adapter raises as `BuildkitError`; here
    it becomes `ProbeFailedError`, so the operation fails before anything names the image.
    """
    if work_dir is not None:
        work_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="knock-probe-", dir=work_dir) as tmp:
        ctx = Path(tmp)
        df_path = ctx / "Dockerfile"
        df_path.write_text(render_probe(image_ref, command))
        try:
            builder.build_and_push(
                BuildRequest(
                    dockerfile_path=df_path,
                    context_dir=ctx,
                    image_ref=image_ref,
                    platforms=platforms,
                    push=False,
                )
            )
        except BuildkitError as exc:
            digest = image_ref.rsplit("@", 1)[-1]
            raise ProbeFailedError(
                f"probe failed for import '{import_name}' variant '{variant}' on {image_ref}: "
                f"{exc}",
                import_name=import_name,
                variant=variant,
                digest=digest,
            ) from exc


def _alters_behavior(vplan: VariantPlan) -> bool:
    return any(DEFAULT_REGISTRY.get(s.name).alters_behavior for s in vplan.transform)


@dataclass(frozen=True)
class _Plan:
    policy: MirrorPolicy
    expanded: ExpandedImport
    dest_repo: str
    config: RegistryConfig
    transforms: dict[str, _ResolvedTransform]  # variant name → resolved transform
    # variant name → resolved remediation steps, applied only to an operation the plan orders
    # remediated; `upgradePackages` gets the order's epoch at build time
    remediations: dict[str, list[ResolvedStep]] = field(default_factory=dict)


def _require_registry_source(policy: MirrorPolicy) -> RegistrySource:
    """Narrow `policy.spec.source` to a `RegistrySource`.

    This module only reconciles registry-sourced policies: image/helmChart are always
    registry-sourced, and generic may be either (see mirror_policy.py's asymmetric
    source/artifactType rule). A git-sourced policy — skill, and any git-sourced
    generic — never reaches this function: the driver partitions its worklist by each
    planner's `handles` before the plan phase starts, and `RegistryPlanner.handles`
    claims registry sources only. If a git source does reach here, that is a bug in
    that partition, not a user-input problem: hence `InternalError`.
    """
    s = policy.spec.source
    if not isinstance(s, RegistrySource):
        raise InternalError(
            f"policy '{policy.metadata.name}' has a git source; "
            "reconcile only supports registry sources"
        )
    return s


def _source_repo(policy: MirrorPolicy) -> str:
    s = _require_registry_source(policy)
    return f"{s.registry}/{s.repository}"


def _run_stage[T, R](
    items: list[T], fn: Callable[[T], R], *, executor: ThreadPoolExecutor | None
) -> list[R]:
    """Run `fn` over `items`. Results preserve input order regardless of completion
    order (so the assembled report is deterministic). Sequential when executor is None;
    the `.result()` join is also the barrier that ends the stage."""
    if executor is None:
        return [fn(it) for it in items]
    futures = [executor.submit(fn, it) for it in items]
    return [f.result() for f in futures]


@dataclass(frozen=True)
class _ImportWork:
    variant: str
    vplan: VariantPlan
    out_tag: str
    src_tag: str
    kind: OperationKind


@dataclass(frozen=True)
class _SignWork:
    variant: str
    vplan: VariantPlan
    out_tag: str
    src_tag: str


@dataclass(frozen=True)
class _DeclareWork:
    variant: str
    out_tag: str
    src_tag: str
    # one of the digest's referrers may be a declarations attestation: read them back
    may_carry: bool


@dataclass(frozen=True)
class _SbomWork:
    variant: str
    vplan: VariantPlan
    out_tag: str
    src_tag: str
    wanted: list[tuple[str, str | None]]  # (format, platform) SBOMs still owed


@dataclass(frozen=True)
class _AliasWork:
    variant: str
    alias: str
    target: str


@dataclass
class Staging:
    """The staging registry of a run (`--stage-to`), and what the run held there.

    An operation that BUILDS an image pushes, stamps and attests it under `config`
    instead of its destination, and leaves an entry here. `entries` is appended from
    worker threads; callers sort before writing it out.
    """

    config: RegistryConfig
    entries: list[StagedEntry] = field(default_factory=list)


@dataclass(frozen=True)
class _DeleteWork:
    out_tag: str
    reason: str = "dropped-from-selection"


def _apply_plan(
    plan: _Plan,
    *,
    registry: RegistryPort,
    builder: ImageBuilderPort,
    label_prefix: str,
    build_platform: str,
    work_dir: Path | None,
    now: datetime,
    dry_run_tags: bool,
    dry_run_deletions: bool,
    deletion_mode: DeletionMode,
    reporter: Reporter,
    policy_name: str,
    executor: ThreadPoolExecutor | None,
    attestor: AttestorPort | None,
    attest_builder_id: str,
    sbom_generator: SbomGeneratorPort | None,
    sbom_formats: list[str],
    retention_global: Archive | None = None,
    gate: Gate | None = None,
    staging: Staging | None = None,
    tracer: TracerPort = NO_TRACER,
) -> TargetReport:
    registry_source = _require_registry_source(plan.policy)
    src_repo = f"{registry_source.registry}/{registry_source.repository}"
    selected = sorted({tag for v in plan.expanded.variants for tag in v.tags})
    source: dict[str, SourceArtifact] = {}
    for tag in selected:
        with tracer.span(
            "knock plan",
            policy=policy_name,
            image=src_repo,
            tag=tag,
            destination=plan.dest_repo,
        ) as span:
            source[tag] = to_source_artifact(registry.inspect(f"{src_repo}:{tag}"), now=now)
            span.set_digest(source[tag].digest)
    # A rebuilt variant's index must carry these platforms, in this order; a copied one
    # is not checked (absent from the map).
    variant_platforms: dict[str, tuple[str, ...]] = {
        v.name: tuple(plan.expanded.platforms or [build_platform])
        for v in plan.expanded.variants
        if v.transform
    }
    rebuilt_tags = {
        t + v.suffix for v in plan.expanded.variants if v.name in variant_platforms for t in v.tags
    }
    tv_key = f"{label_prefix}.transform.version" if label_prefix else None
    remediation_key = f"{label_prefix}.remediation.epoch" if label_prefix else None
    # destination tags whose placed image carries a remediation (built, even on a copy-only import)
    remediated_tags: set[str] = set()
    transform_versions: dict[str, str | None] = {
        name: rt.version for name, rt in plan.transforms.items()
    }
    mirror: dict[str, MirrorArtifact] = {}
    mirror_digests: dict[str, str] = {}
    # out_tag → (format, platform) SBOMs whose referrer is absent
    missing_sbom: dict[str, list[tuple[str, str | None]]] = {}
    # out_tag → whether a referrer of the placed digest is a declarations attestation
    may_carry: dict[str, bool] = {}
    # One unfiltered referrer probe per existing tag yields every artifactType present, feeding
    # BOTH coverage signals (signature + SBOM). Skipped when neither signing nor SBOM is
    # configured — nothing would route to a backfill stage (one fewer registry read per tag).
    need_probe = attestor is not None or bool(sbom_formats)
    # Registries without the referrers API store referrer manifests under a
    # `sha256-<digest>` tag in the SUBJECT's repo, so knock's own referrers surface in this
    # listing. They are not images (`inspect` fails on them) and are never mirror state.
    marked_referrers: dict[str, list[Referrer]] = {}
    with plan_failures(tracer, policy=policy_name, image=src_repo, destination=plan.dest_repo):
        for out_tag in registry.list_tags(plan.dest_repo):
            if is_referrers_fallback_tag(out_tag):
                continue
            info = registry.inspect(f"{plan.dest_repo}:{out_tag}")
            if remediation_key is not None and remediation_key in info.annotations:
                remediated_tags.add(out_tag)
            refs = registry.list_referrers(f"{plan.dest_repo}:{out_tag}") if need_probe else []
            attested = attestor is None or any(
                r.artifact_type == COSIGN_ATTESTATION_ARTIFACT_TYPE for r in refs
            )
            # A rebuild owes one SBOM per platform of its index; a copy, one per format.
            absent = missing_sboms(
                ((r.artifact_type, r.annotations) for r in refs),
                sbom_formats,
                info.platforms if out_tag in rebuilt_tags or out_tag in remediated_tags else (),
                prefix=label_prefix,
            )
            ma = to_mirror_artifact(
                info,
                transform_version_key=tv_key,
                attested=attested,
                sbom_covered=not absent,
                stamped=is_stamped(info.annotations, prefix=label_prefix),
            )
            if ma is not None:
                mirror[out_tag] = ma
                mirror_digests[out_tag] = info.digest
                may_carry[out_tag] = may_carry_declarations([r.annotations for r in refs])
                if absent:
                    missing_sbom[out_tag] = absent

        for out_tag in mirror:
            refs = registry.list_referrers(
                f"{plan.dest_repo}:{out_tag}", PENDING_DELETION_ARTIFACT_TYPE
            )
            if refs:
                marked_referrers[out_tag] = refs

    marked_selection: set[str] = set()
    marked_retention: set[str] = set()
    for out_tag, refs in marked_referrers.items():
        for ref in refs:
            reason = parse_pending_mark(label_prefix, out_tag, ref.annotations).reason
            (marked_retention if reason == "retention-excess" else marked_selection).add(out_tag)

    effective_retention = resolve_archive(plan.expanded.archive, retention_global)
    result = reconcile_import(
        plan.expanded,
        source,
        mirror,
        now,
        transform_versions=transform_versions,
        platforms=variant_platforms,
        marked_selection=marked_selection,
        marked_retention=marked_retention,
        retention=effective_retention,
    )
    effective_mode = resolve_deletion_mode(
        plan.policy.spec.deletion_mode, plan.config.deletion_mode, deletion_mode
    )

    def emit_applied(op: Operation, variant: str) -> None:
        reporter.operation_applied(
            OperationEvent(
                policy=policy_name,
                dest_repo=plan.dest_repo,
                variant=variant,
                kind=op.kind,
                out_tag=op.out_tag,
                src_tag=op.src_tag,
                digest=op.digest,
                applied=op.applied,
                transform_steps=tuple(op.transform_steps) if op.transform_steps else None,
                out_digest=op.out_digest,
            )
        )

    def emit_failed(op: Operation, variant: str, error: ErrorInfo) -> None:
        reporter.operation_failed(
            OperationEvent(
                policy=policy_name,
                dest_repo=plan.dest_repo,
                variant=variant,
                kind=op.kind,
                out_tag=op.out_tag,
                src_tag=op.src_tag,
                digest=op.digest,
                applied=False,
            ),
            error,
        )

    def _attach_sbom(
        out_digest: str,
        out_tag: str,
        wanted: list[tuple[str, str | None]],
        *,
        repo: str = plan.dest_repo,
        cfg: RegistryConfig = plan.config,
    ) -> None:
        # `repo`/`cfg` say where the image IS (the staging registry for a held rebuild);
        # the subject NAME below stays the destination's, where the image is meant to live.
        assert sbom_generator is not None  # callers guard: formats non-empty => generator wired
        placed = f"{repo}@{out_digest}"
        # One scan per platform (syft picks that image of the index), N formats each.
        for platform in dict.fromkeys(p for _f, p in wanted):
            formats = [f for f, p in wanted if p == platform]
            for d in sbom_generator.generate(
                placed,
                formats,
                tls_verify=cfg.tls_verify,
                username=cfg.username,
                password=(cfg.password.get_secret_value() if cfg.password else None),
                ca_cert=cfg.ca_cert,
                platform=platform,
            ):
                registry.put_referrer(
                    placed,
                    d.media_type,  # artifactType == media type (discoverable)
                    build_sbom_annotations(
                        prefix=label_prefix,
                        subject_digest=out_digest,
                        fmt=d.format,
                        tool="syft",
                        tool_version=d.tool_version,
                        timestamp=now,
                        platform=platform,
                    ),
                    blob=d.content,
                    media_type=d.media_type,
                )
                if attestor is not None:
                    attestor.attest(
                        placed,
                        build_sbom_statement(
                            subject_name=f"{plan.dest_repo}:{out_tag}",
                            subject_digest=out_digest,
                            fmt=d.format,
                            content=d.content,
                        ),
                    )

    def _attest_declarations(subject: str, *, out_tag: str, out_digest: str) -> None:
        assert attestor is not None  # callers guard on attestor before calling
        attestor.attest(
            subject,
            build_declarations_statement(
                subject_name=f"{plan.dest_repo}:{out_tag}",
                subject_digest=out_digest,
                analyzers=plan.expanded.declarations,
                attested_at=now.isoformat(),
            ),
        )

    def _attest(
        out_digest: str,
        *,
        variant: str,
        vplan: VariantPlan,
        out_tag: str,
        source_digest: str,
        source_tag: str,
        repo: str = plan.dest_repo,
        order: RemediationOrder | None = None,
        skipped: list[SkippedStep] | None = None,
    ) -> None:
        assert attestor is not None  # callers guard on attestor before calling
        subject = f"{repo}@{out_digest}"
        attestor.attest(
            subject,
            build_lineage_statement(
                subject_name=f"{plan.dest_repo}:{out_tag}",
                subject_digest=out_digest,
                policy=plan.policy.metadata.name,
                import_name=plan.expanded.name,
                variant=variant,
                source=src_repo,
                source_digest=source_digest,
                builder_id=attest_builder_id,
                created=now.isoformat(),
                transform_version=transform_versions.get(vplan.name) or "",
                steps=[(s.name, s.params) for s in vplan.transform],
                transformed=bool(vplan.transform) or order is not None,
                remediation=(
                    (
                        [
                            (s.name, s.params)
                            for s in vplan.remediate
                            if s.name not in {k.name for k in skipped or []}
                        ],
                        order.epoch,
                    )
                    if order is not None
                    else None
                ),
                remediation_skipped=[(k.name, k.reason, k.source_user) for k in skipped or []]
                or None,
                source_tag=source_tag,
            ),
        )
        # regis reads the operator's declarations in their own signed statement (regis ADR
        # local/0023). A digest placed without any needs none: there is nothing to retract.
        if plan.expanded.declarations:
            _attest_declarations(subject, out_tag=out_tag, out_digest=out_digest)

    dest_repo = plan.dest_repo
    publisher = Publisher(
        registry=registry, attestor=attestor, verifier_id=attest_builder_id, now=now
    )
    stage_repo = (
        staged_repository(
            dest_repo, destination_host=plan.config.host, staging_host=staging.config.host
        )
        if staging is not None
        else dest_repo
    )
    rebuilds = {(vr.variant, t) for vr in result.variants for t in vr.to_rebuild}
    # alias names reconcile resolved onto each (variant, tag): recorded on a staged entry
    aliases_onto: dict[tuple[str, str], list[str]] = defaultdict(list)
    for vr in result.variants:
        for alias_name, target in vr.aliases.items():
            aliases_onto[(vr.variant, target)].append(alias_name)

    # (variant, out_tag) → the remediation the approved plan orders for that import
    orders: dict[tuple[str, str], RemediationOrder] = {}
    # (variant, out_tag) → the report the approved plan hands for an import the policy admits
    judged: dict[tuple[str, str], AcceptedReport] = {}
    # (variant, out_tag) → the exception a person took on that import, in place of a report
    exceptions: dict[tuple[str, str], PlacementException] = {}

    def _held(w: _ImportWork) -> bool:
        return staging is not None and stages(
            remediated=(w.variant, w.out_tag) in orders, alters_behavior=_alters_behavior(w.vplan)
        )

    def _plan_kind(w: _ImportWork) -> PlanKind:
        if w.kind == "imported":
            return "import"
        return "rebuild" if (w.variant, w.out_tag) in rebuilds else "update"

    def _placement(
        src_tag: str, out_tag: str, *, builds: bool, held: bool = False
    ) -> AbstractContextManager[SpanPort]:
        """The span of one import or update. Its digest is the source's, which was judged."""
        name: SpanName = "knock rebuild" if builds else "knock place"
        return tracer.span(
            name,
            policy=policy_name,
            image=src_repo,
            digest=source[src_tag].digest,
            tag=src_tag,
            destination=f"{stage_repo if held else dest_repo}:{out_tag}",
        )

    def _repair(w: _ImportWork) -> tuple[list[ResolvedStep], list[SkippedStep]]:
        order = orders.get((w.variant, w.out_tag))
        remediation = (
            _with_epoch(plan.remediations[w.vplan.name], order.epoch) if order is not None else []
        )
        # `setUser` under `remediate:` repairs a root source only; another user is kept
        return without_set_user_on_non_root(remediation, source[w.src_tag].user)

    def _do_import(w: _ImportWork) -> Operation:
        if dry_run_tags:
            return _import(w)
        with _placement(
            w.src_tag, w.out_tag, builds=bool(w.vplan.transform or _repair(w)[0]), held=_held(w)
        ) as span:
            op = _import(w)
            trace_outcome(span, [op])
            return op

    def _import(w: _ImportWork) -> Operation:
        order = orders.get((w.variant, w.out_tag))
        remediation, skipped = _repair(w)
        steps = (
            [s.name for s in w.vplan.transform] + [rs.step.name for rs in remediation]
        ) or None  # applied steps; None on a copy
        # A held rebuild goes through the very same steps, in the staging registry: what
        # an evaluator judges there is, byte for byte, what promote would place.
        held = _held(w)
        repo, cfg = (stage_repo, staging.config) if held and staging else (dest_repo, plan.config)
        kind: OperationKind = "staged" if held else w.kind
        # Everything below lands by digest. The tag is written last, once the image carries
        # its stamp, SBOM, attestations and signature (ADR 0073): a failure, or a run killed
        # midway, leaves the tag where it was, and the next reconcile plans the import again.
        try:
            out_digest: str | None = None
            if not dry_run_tags:
                if w.vplan.transform or remediation:
                    transform = plan.transforms.get(w.vplan.name)
                    pushed = _build_variant(
                        builder=builder,
                        source_ref=f"{src_repo}@{source[w.src_tag].digest}",
                        dest_repo=repo,
                        # the remediation renders after the transform; the version stays the
                        # transform's, so the next pass does not undo the repair
                        resolved=_ResolvedTransform(
                            resolved_steps=(transform.resolved_steps if transform else [])
                            + remediation,
                            version=transform.version if transform else "",
                        ),
                        platforms=variant_platforms.get(
                            w.vplan.name, tuple(plan.expanded.platforms or [build_platform])
                        ),
                        source_user=source[w.src_tag].user,
                        work_dir=work_dir,
                        provenance=attestor is not None,
                        tls_verify=cfg.tls_verify,
                    )
                    stamp_ref = f"{repo}@{pushed}"
                    if plan.expanded.probe is not None:
                        # The run guard: the pushed digest must run the probe, as its final
                        # user, on every platform built, before anything names it. The
                        # stamp below re-digests the manifest (annotations only): same
                        # layers, same config.
                        _probe_variant(
                            builder=builder,
                            image_ref=stamp_ref,
                            command=plan.expanded.probe.command,
                            platforms=variant_platforms.get(
                                w.vplan.name, tuple(plan.expanded.platforms or [build_platform])
                            ),
                            work_dir=work_dir,
                            import_name=plan.expanded.name,
                            variant=w.variant,
                        )
                else:
                    # Digest-pinned like the rebuild path above: copying by tag would let an
                    # upstream retag between plan and apply place bytes the stamp below does
                    # not describe. A plain copy transfers the manifest byte-for-byte, so the
                    # landed digest IS the source digest.
                    stamp_ref = f"{repo}@{source[w.src_tag].digest}"
                    registry.copy(f"{src_repo}@{source[w.src_tag].digest}", stamp_ref)
                out_digest = registry.annotate(
                    stamp_ref,
                    build_stamp_annotations(
                        prefix=label_prefix,
                        source_registry=registry_source.registry,
                        source_repository=registry_source.repository,
                        source_tag=w.src_tag,
                        source_digest=source[w.src_tag].digest,
                        source_revision=source[w.src_tag].revision,
                        created=now,
                        owners=plan.expanded.owners,
                        vendor=plan.expanded.vendor,
                        artifact_type=plan.policy.spec.artifact_type.value,
                        policy=plan.policy.metadata.name,
                        import_name=plan.expanded.name,
                        variant=w.variant,
                        transform_steps=[s.name for s in w.vplan.transform] or None,
                        transform_version_value=transform_versions.get(w.vplan.name),
                        remediation_steps=[rs.step.name for rs in remediation] or None,
                        remediation_epoch=order.epoch if order is not None else None,
                        remediation_skipped=[f"{s.name}:{s.reason}" for s in skipped] or None,
                        template=plan.expanded.annotations,
                    ),
                )
                # SBOM (both paths): scan the stamped digest, attach one referrer per
                # configured format. Inside the try => a generation/attach failure fails
                # the op (no silently-uncovered image), like signing. Empty formats =>
                # skip (lib/test affordance; KNOCK_SBOM_FORMATS guarantees >=1 in prod).
                if sbom_formats:
                    built = tuple(plan.expanded.platforms or [build_platform])
                    owed = variant_platforms.get(w.vplan.name, built if remediation else (None,))
                    wanted = [(f, p) for p in owed for f in sbom_formats]
                    _attach_sbom(out_digest, w.out_tag, wanted, repo=repo, cfg=cfg)
                # Sign knock's predicate over the stamped output digest — rebuild AND copy
                # (the label is the product: every placed image is signed). Inside the try =>
                # a signing failure fails the operation rather than leaving a silent gap.
                if attestor is not None:
                    _attest(
                        out_digest,
                        variant=w.variant,
                        vplan=w.vplan,
                        out_tag=w.out_tag,
                        source_digest=source[w.src_tag].digest,
                        source_tag=w.src_tag,
                        repo=repo,
                        order=order,
                        skipped=skipped,
                    )
                landed = LandedImage(repository=repo, tag=w.out_tag, digest=out_digest)
                exception = exceptions.get((w.variant, w.out_tag))
                if exception is not None:
                    # Never held: the gate withholds an exception on an image staging holds.
                    publisher.place_by_exception(landed, exception)
                elif plan.policy.spec.admit and not held:
                    # Always there: `plan` refuses an ungated admission, and the gate withholds
                    # an operation without a report it can rest on.
                    publisher.admit(landed, judged[(w.variant, w.out_tag)])
                else:
                    # A held image is not admitted yet: promote does it, in the destination.
                    publisher.place(landed)
                if held and staging is not None:
                    # Last, once the image is in place: an entry promises an
                    # image that is complete in staging.
                    staging.entries.append(
                        StagedEntry(
                            policy=policy_name,
                            import_name=plan.expanded.name,
                            variant=w.variant,
                            kind=_plan_kind(w),
                            destination=dest_repo,
                            tag=w.out_tag,
                            source=src_repo,
                            source_tag=w.src_tag,
                            source_digest=source[w.src_tag].digest,
                            staged=stage_repo,
                            staged_digest=out_digest,
                            aliases=tuple(sorted(aliases_onto[(w.variant, w.out_tag)])),
                            epoch=order.epoch if order is not None else None,
                            transform_version=transform_versions.get(w.vplan.name),
                        )
                    )
            op = Operation(
                kind=kind,
                out_tag=w.out_tag,
                src_tag=w.src_tag,
                digest=source[w.src_tag].digest,
                applied=not dry_run_tags,
                transform_steps=steps,
                out_digest=out_digest,
            )
            emit_applied(op, w.variant)
            return op
        except Exception as exc:
            info = ErrorInfo(
                type=type(exc).__name__, message=str(exc), exit_code=exit_code_for(exc)
            )
            op = Operation(
                kind=kind,
                out_tag=w.out_tag,
                src_tag=w.src_tag,
                digest=source[w.src_tag].digest,
                applied=False,
                error=info,
                transform_steps=steps,
            )
            emit_failed(op, w.variant, info)
            return op

    def _do_sign(w: _SignWork) -> Operation:
        src_digest = source[w.src_tag].digest
        try:
            out_digest: str | None = None
            if not dry_run_tags:
                out_digest = mirror_digests[w.out_tag]
                # to_sign is empty unless an attestor is configured. Attested, never signed: a
                # kept digest was not judged this round.
                _attest(
                    out_digest,
                    variant=w.variant,
                    vplan=w.vplan,
                    out_tag=w.out_tag,
                    source_digest=mirror[w.out_tag].base_digest,
                    source_tag=w.src_tag,
                )
            op = Operation(
                kind="attested",
                out_tag=w.out_tag,
                src_tag=w.src_tag,
                digest=src_digest,
                applied=not dry_run_tags,
                out_digest=out_digest,
            )
            emit_applied(op, w.variant)
            return op
        except Exception as exc:
            info = ErrorInfo(
                type=type(exc).__name__, message=str(exc), exit_code=exit_code_for(exc)
            )
            op = Operation(
                kind="attested",
                out_tag=w.out_tag,
                src_tag=w.src_tag,
                digest=src_digest,
                applied=False,
                error=info,
            )
            emit_failed(op, w.variant, info)
            return op

    def _do_sbom(w: _SbomWork) -> Operation:
        src_digest = source[w.src_tag].digest
        try:
            out_digest: str | None = None
            if not dry_run_tags:
                out_digest = mirror_digests[w.out_tag]  # the live digest — no rebuild
                _attach_sbom(out_digest, w.out_tag, w.wanted)
            op = Operation(
                kind="sbom",
                out_tag=w.out_tag,
                src_tag=w.src_tag,
                digest=src_digest,
                applied=not dry_run_tags,
                out_digest=out_digest,
            )
            emit_applied(op, w.variant)
            return op
        except Exception as exc:
            info = ErrorInfo(
                type=type(exc).__name__, message=str(exc), exit_code=exit_code_for(exc)
            )
            op = Operation(
                kind="sbom",
                out_tag=w.out_tag,
                src_tag=w.src_tag,
                digest=src_digest,
                applied=False,
                error=info,
            )
            emit_failed(op, w.variant, info)
            return op

    def _do_declare(w: _DeclareWork) -> Operation | None:
        """Attest the policy's declarations again on a digest kept as is, when they changed.

        None when the digest already declares them: nothing to do, nothing to report.
        """
        assert attestor is not None  # declare work exists only with an attestor
        out_digest = mirror_digests[w.out_tag]
        subject = f"{plan.dest_repo}@{out_digest}"
        try:
            # Reading back costs a cosign call: skip it when no referrer can hold a statement.
            current = (
                current_declarations(attestor.predicates(subject, DECLARATIONS_PREDICATE_TYPE))
                if w.may_carry
                else None
            )
            if not declarations_changed(plan.expanded.declarations, current):
                return None
            if not dry_run_tags:
                _attest_declarations(subject, out_tag=w.out_tag, out_digest=out_digest)
            op = Operation(
                kind="attested",
                out_tag=w.out_tag,
                src_tag=w.src_tag,
                digest=mirror[w.out_tag].base_digest,
                applied=not dry_run_tags,
                out_digest=out_digest if not dry_run_tags else None,
                reason="declarations-changed",
            )
            emit_applied(op, w.variant)
            return op
        except Exception as exc:
            info = ErrorInfo(
                type=type(exc).__name__, message=str(exc), exit_code=exit_code_for(exc)
            )
            op = Operation(
                kind="attested",
                out_tag=w.out_tag,
                src_tag=w.src_tag,
                digest=mirror[w.out_tag].base_digest,
                applied=False,
                error=info,
                reason="declarations-changed",
            )
            emit_failed(op, w.variant, info)
            return op

    def _do_alias(w: _AliasWork) -> Operation:
        try:
            if not dry_run_tags:
                registry.copy(f"{plan.dest_repo}:{w.target}", f"{plan.dest_repo}:{w.alias}")
            op = Operation(
                kind="aliased",
                out_tag=w.alias,
                src_tag=w.target,
                digest=None,
                applied=not dry_run_tags,
            )
            emit_applied(op, w.variant)
            return op
        except Exception as exc:
            info = ErrorInfo(
                type=type(exc).__name__, message=str(exc), exit_code=exit_code_for(exc)
            )
            op = Operation(
                kind="aliased",
                out_tag=w.alias,
                src_tag=w.target,
                digest=None,
                applied=False,
                error=info,
            )
            emit_failed(op, w.variant, info)
            return op

    def _do_delete(w: _DeleteWork) -> Operation:
        try:
            if not dry_run_deletions:
                registry.delete_tag(f"{plan.dest_repo}:{w.out_tag}")
            op = Operation(
                kind="deleted",
                out_tag=w.out_tag,
                src_tag=None,
                digest=None,
                applied=not dry_run_deletions,
            )
            emit_applied(op, "")
            return op
        except Exception as exc:
            info = ErrorInfo(
                type=type(exc).__name__, message=str(exc), exit_code=exit_code_for(exc)
            )
            op = Operation(
                kind="deleted",
                out_tag=w.out_tag,
                src_tag=None,
                digest=None,
                applied=False,
                error=info,
            )
            emit_failed(op, "", info)
            return op

    def _do_mark(w: _DeleteWork) -> Operation:
        try:
            if not dry_run_deletions:
                registry.put_referrer(
                    f"{plan.dest_repo}:{w.out_tag}",
                    PENDING_DELETION_ARTIFACT_TYPE,
                    build_pending_deletion_annotations(
                        prefix=label_prefix,
                        marked_at=now,
                        reason=w.reason,
                        policy=plan.policy.metadata.name,
                        import_name=plan.expanded.name,
                    ),
                )
            op = Operation(
                kind="marked",
                out_tag=w.out_tag,
                src_tag=None,
                digest=None,
                applied=not dry_run_deletions,
            )
            emit_applied(op, "")
            return op
        except Exception as exc:
            info = ErrorInfo(
                type=type(exc).__name__, message=str(exc), exit_code=exit_code_for(exc)
            )
            op = Operation(
                kind="marked",
                out_tag=w.out_tag,
                src_tag=None,
                digest=None,
                applied=False,
                error=info,
            )
            emit_failed(op, "", info)
            return op

    # Stage 1: imports/updates, all variants flattened, input order preserved.
    import_items: list[_ImportWork] = []
    sign_items: list[_SignWork] = []
    sbom_items: list[_SbomWork] = []
    declare_items: list[_DeclareWork] = []
    for vr, vplan in zip(result.variants, plan.expanded.variants, strict=True):
        out_to_src = {t + vplan.suffix: t for t in vplan.tags}
        for out_tag in [*vr.to_import, *vr.to_update]:
            kind: OperationKind = "imported" if out_tag in vr.to_import else "updated"
            import_items.append(
                _ImportWork(
                    variant=vr.variant,
                    vplan=vplan,
                    out_tag=out_tag,
                    src_tag=out_to_src[out_tag],
                    kind=kind,
                )
            )
        for out_tag in vr.to_sign:
            sign_items.append(
                _SignWork(
                    variant=vr.variant,
                    vplan=vplan,
                    out_tag=out_tag,
                    src_tag=out_to_src[out_tag],
                )
            )
        for out_tag in vr.to_sbom:
            sbom_items.append(
                _SbomWork(
                    variant=vr.variant,
                    vplan=vplan,
                    out_tag=out_tag,
                    src_tag=out_to_src[out_tag],
                    # to_sbom ⟺ missing_sbom (same probe loop) — index, don't .get(): a
                    # missing key is an invariant violation, not "re-attach every format".
                    wanted=missing_sbom[out_tag],
                )
            )
        if attestor is not None:
            # A digest kept as is: placed and attested before this run, and placed again by
            # none of the stages above, which attest the declarations themselves.
            replaced = {*vr.to_import, *vr.to_update, *vr.to_sign}
            for out_tag, src_tag in out_to_src.items():
                if out_tag in mirror_digests and out_tag not in replaced:
                    declare_items.append(
                        _DeclareWork(
                            variant=vr.variant,
                            out_tag=out_tag,
                            src_tag=src_tag,
                            may_carry=may_carry[out_tag],
                        )
                    )
    withheld_ops: list[tuple[str, Operation]] = []
    if gate is not None:
        admitted: list[_ImportWork] = []
        for w in import_items:
            planned = PlannedOperation(
                policy=policy_name,
                kind=_plan_kind(w),
                destination=plan.dest_repo,
                tag=w.out_tag,
                source=src_repo,
                source_tag=w.src_tag,
                source_digest=source[w.src_tag].digest,
                transformed=bool(w.vplan.transform),
                remediated=w.out_tag in remediated_tags,
                staged=_alters_behavior(w.vplan),
                transform_version=transform_versions.get(w.vplan.name)
                if w.vplan.transform
                else None,
            )
            withheld_reason: str | None = None
            admitted_op = gate.admits(planned)
            exception = gate.exception(planned)
            if admitted_op and exception is not None:
                # It holds for the source digest. An image whose transform alters behavior is
                # judged by its own digest (ADR 0072), which the exception does not name.
                if stages(remediated=False, alters_behavior=_alters_behavior(w.vplan)):
                    withheld_reason = "exception-staged"
                else:
                    exceptions[(w.variant, w.out_tag)] = exception
            # an applying gate (`--apply-plan`), not the recording one of `--plan-out`
            elif admitted_op and gate.approved is not None and plan.policy.spec.admit:
                # Admission signs what the image was judged on: no report, one that judged
                # another digest, is dated in the future or does not accept the image, and the
                # operation is withheld (fail closed, #376, #427, #438).
                report = gate.report(planned)
                try:
                    if stages(
                        remediated=gate.order(planned) is not None,
                        alters_behavior=_alters_behavior(w.vplan),
                    ):
                        # The source may be refused: that is what a repair is ordered for. The
                        # image inherits nothing from it, `promote` reads the report of its own.
                        JudgedReport.read(report, planned.source_digest, now=now)
                    else:
                        judged[(w.variant, w.out_tag)] = AcceptedReport.accept(
                            report, planned.source_digest, now=now
                        )
                except ReportRefusedError as exc:
                    withheld_reason = exc.reason
            if withheld_reason is None and admitted_op:
                order = gate.order(planned)
                if order is None:
                    admitted.append(w)
                    continue
                # An order knock cannot honour is withheld, never applied another way: no
                # remediation declared, or nowhere to hold the repaired image for its verdict.
                if not w.vplan.remediate:
                    withheld_reason = "remediation-undeclared"
                elif staging is None:
                    withheld_reason = "remediation-unstaged"
                else:
                    orders[(w.variant, w.out_tag)] = order
                    admitted.append(w)
                    continue
            op = Operation(
                kind="withheld",
                out_tag=w.out_tag,
                src_tag=w.src_tag,
                digest=source[w.src_tag].digest,
                applied=False,
                reason=withheld_reason,
            )
            emit_applied(op, w.variant)
            withheld_ops.append((w.variant, op))
            if gate.approved is not None and not dry_run_tags:
                builds = bool(w.vplan.transform) or gate.order(planned) is not None
                with _placement(w.src_tag, w.out_tag, builds=builds) as span:
                    trace_outcome(span, [op])
        import_items = admitted
    # A withheld import does not exist in the destination: an alias must not move onto it.
    # Neither does a held one, until promote places it and replays the alias.
    held_tags = {w.out_tag for w in import_items if _held(w)}
    withheld_imports = ({op.out_tag for _v, op in withheld_ops} | held_tags) - set(mirror)
    import_ops = _run_stage(import_items, _do_import, executor=executor)
    # Nor does a failed one: its tag was never written (ADR 0073).
    withheld_imports |= {op.out_tag for op in import_ops if op.error is not None} - set(mirror)
    # Barrier. Backfill stage: sign skipped-but-unsigned mirror tags (already up-to-date).
    sign_ops = _run_stage(sign_items, _do_sign, executor=executor)
    # Barrier. Backfill stage: attach missing SBOM referrers on already-placed digests.
    sbom_ops = _run_stage(sbom_items, _do_sbom, executor=executor)
    # Barrier. Backfill stage: attest again the declarations that changed on kept digests.
    declare_ops = _run_stage(declare_items, _do_declare, executor=executor)

    # Barrier. Stage 2: aliases (depend on the imported targets).
    alias_items: list[_AliasWork] = []
    for vr in result.variants:
        for alias_name, target in vr.aliases.items():
            if target in withheld_imports:
                continue
            alias_items.append(_AliasWork(variant=vr.variant, alias=alias_name, target=target))
    alias_ops = _run_stage(alias_items, _do_alias, executor=executor)

    # Barrier. Stage 3: lifecycle (target-level) — selection (purge OR mark) + retention.
    if effective_mode == DeletionMode.mark:
        mark_items = [_DeleteWork(out_tag=t) for t in result.to_delete if t not in marked_referrers]
        selection_ops = _run_stage(mark_items, _do_mark, executor=executor)
    else:
        delete_items = [_DeleteWork(out_tag=t) for t in result.to_delete]
        selection_ops = _run_stage(delete_items, _do_delete, executor=executor)
    # Retention ALWAYS marks (never hard-deletes), regardless of deletion_mode; skip
    # already-marked (idempotent). The usage-gated reaper (`knock purge`) owns removal.
    retention_items = [
        _DeleteWork(out_tag=t, reason="retention-excess")
        for t in result.to_mark_retention
        if t not in marked_retention
    ]
    retention_ops = _run_stage(retention_items, _do_mark, executor=executor)
    lifecycle_ops = selection_ops + retention_ops

    # Auto-unmark (mode-independent): tags that re-entered the desired set lose any
    # stale knock pending-deletion mark — runs in purge mode too. Quiet cleanup (no
    # event); best-effort so a transient failure doesn't fail the target (retried next run).
    if not dry_run_deletions:
        for out_tag, want_retention in (
            *((t, False) for t in result.to_unmark),
            *((t, True) for t in result.to_unmark_retention),
        ):
            for ref in marked_referrers.get(out_tag, []):
                reason = parse_pending_mark(label_prefix, out_tag, ref.annotations).reason
                if (reason == "retention-excess") != want_retention:
                    continue  # clear only the referrer for the axis being unmarked
                try:
                    registry.delete_referrer(f"{plan.dest_repo}@{ref.digest}")
                except Exception:  # noqa: S110 — best-effort cleanup, retried next run
                    pass

    # Reassemble per-variant reports, preserving input order.
    imports_by_variant: dict[str, list[Operation]] = defaultdict(list)
    for it, op in zip(import_items, import_ops, strict=True):
        imports_by_variant[it.variant].append(op)
    aliases_by_variant: dict[str, list[Operation]] = defaultdict(list)
    for ait, op in zip(alias_items, alias_ops, strict=True):
        aliases_by_variant[ait.variant].append(op)
    attested_by_variant: dict[str, list[Operation]] = defaultdict(list)
    for sit, op in zip(sign_items, sign_ops, strict=True):
        attested_by_variant[sit.variant].append(op)
    for wv, op in withheld_ops:
        imports_by_variant[wv].append(op)
    sbom_by_variant: dict[str, list[Operation]] = defaultdict(list)
    for sbit, op in zip(sbom_items, sbom_ops, strict=True):
        sbom_by_variant[sbit.variant].append(op)
    declared_by_variant: dict[str, list[Operation]] = defaultdict(list)
    for dit, dop in zip(declare_items, declare_ops, strict=True):
        if dop is not None:
            declared_by_variant[dit.variant].append(dop)

    variant_reports: list[VariantReport] = []
    for vr, vplan in zip(result.variants, plan.expanded.variants, strict=True):
        declared = {op.out_tag for op in declared_by_variant[vr.variant]}
        changed = (
            set(vr.to_import) | set(vr.to_update) | set(vr.to_sign) | set(vr.to_sbom) | declared
        )
        ops: list[Operation] = list(imports_by_variant[vr.variant])
        ops.extend(attested_by_variant[vr.variant])
        ops.extend(sbom_by_variant[vr.variant])
        ops.extend(declared_by_variant[vr.variant])
        withheld = set(vr.pin_mismatch)
        for tag in vplan.tags:
            out_tag = tag + vplan.suffix
            if out_tag in vr.platform_unavailable:
                lacking = ", ".join(vr.platform_unavailable[out_tag])
                err = PlatformUnavailableError(
                    f"{src_repo}:{tag} does not carry {lacking}, which the policy asks to "
                    "rebuild; nothing is built for this tag"
                )
                einfo = ErrorInfo(
                    type=type(err).__name__, message=str(err), exit_code=exit_code_for(err)
                )
                fop = Operation(
                    kind="updated" if out_tag in mirror else "imported",
                    out_tag=out_tag,
                    src_tag=tag,
                    digest=source[tag].digest,
                    applied=False,
                    error=einfo,
                )
                ops.append(fop)
                emit_failed(fop, vr.variant, einfo)
                if not dry_run_tags:
                    with _placement(tag, out_tag, builds=True) as span:
                        trace_outcome(span, [fop])
            elif out_tag in withheld:
                pop = Operation(
                    kind="pin_mismatch",
                    out_tag=out_tag,
                    src_tag=tag,
                    digest=source[tag].digest,
                    pinned_digest=vplan.pins[tag],
                    applied=False,
                )
                ops.append(pop)
                emit_applied(pop, vr.variant)
            elif out_tag not in changed:
                sop = Operation(
                    kind="skipped",
                    out_tag=out_tag,
                    src_tag=tag,
                    digest=source[tag].digest,
                    applied=False,
                )
                ops.append(sop)
                emit_applied(sop, vr.variant)
        ops.extend(aliases_by_variant[vr.variant])
        variant_reports.append(
            VariantReport(
                name=vr.variant,
                suffix=vplan.suffix,
                status=node_status(ops),
                totals=counts_of(ops),
                operations=ops,
            )
        )

    target_ops_all = [op for v in variant_reports for op in v.operations] + lifecycle_ops
    target_totals = merge_counts([v.totals for v in variant_reports] + [counts_of(lifecycle_ops)])
    return TargetReport(
        dest_repo=plan.dest_repo,
        status=node_status(target_ops_all),
        variants=variant_reports,
        operations=lifecycle_ops,
        totals=target_totals,
    )


@dataclass
class RegistryPlanner:
    """The registry-sourced planner: plan every policy it owns, then apply.

    Satisfies `PolicyPlanner` structurally. The two method bodies are the plan and
    apply loops `reconcile_policies` used to run inline, lifted verbatim; it now
    dispatches to them here.

    The split of `reconcile_policies`' parameters follows the rule `PolicyPlanner`
    states: what the DRIVER owns or shares across planners stays a method parameter
    (`policies`, `reporter`, `executor`), and what only this planner needs is a
    constructor field. So `reporter` and `executor` are parameters of `apply`, and
    `max_concurrency` / `shard_index` / `shard_count` are not here at all — the
    driver resolves them before dispatching.
    """

    registry: RegistryPort
    builder: ImageBuilderPort
    roster: dict[str, RegistryConfig]
    ca_certs: dict[str, CACertSource]
    package_mirrors: dict[str, PackageMirror]
    build_platform: str
    now: datetime
    label_prefix: str
    dry_run_tags: bool
    dry_run_deletions: bool
    deletion_mode: DeletionMode = DeletionMode.purge
    work_dir: Path | None = None
    attestor: AttestorPort | None = None
    attest_builder_id: str = ""
    sbom_generator: SbomGeneratorPort | None = None
    sbom_formats: list[str] = field(default_factory=list)
    retention_global: Archive | None = None
    gate: Gate | None = None  # None ⇒ ungated reconcile (see knock.domain.gate)
    staging: Staging | None = None  # None ⇒ rebuilds go straight to their destination
    tracer: TracerPort = NO_TRACER
    # A field rather than a local because `plan` and `apply` must share ONE session
    # set: `plan` logs into the source registries, `apply` into the destinations, and
    # a second set would re-login hosts already configured. Public so a driver can
    # pass the SAME set to every planner — the git planner also takes `registry` +
    # `roster`, and would otherwise re-login the very hosts this one just did.
    logged_in: set[str] = field(default_factory=set)
    # None until `plan` runs — see the guard in `apply`. `init=False` keeps it out of
    # the constructor, `repr=False` out of every log line and exception repr (it holds
    # each MirrorPolicy and RegistryConfig in the batch).
    _plans: list[tuple[MirrorPolicy, list[_Plan]]] | None = field(
        default=None, init=False, repr=False
    )

    def handles(self, policy: MirrorPolicy) -> bool:
        return isinstance(policy.spec.source, RegistrySource)

    def plan(self, policies: list[MirrorPolicy]) -> list[AliasTarget]:
        alias_entries: list[AliasTarget] = []
        plans: list[tuple[MirrorPolicy, list[_Plan]]] = []
        if self.attestor is None and self.gate is not None and self.gate.exceptions:
            # Placed unattested, the image would look like one nobody decided on.
            raise ConfigError(
                "the plan places an image by exception but no KNOCK_ATTEST_SIGNER is "
                "configured to sign the exception"
            )
        for policy in policies:
            if policy.spec.admit and self.attestor is None:
                # Placing an admitted image unsigned would be a silent gap: refuse up front.
                raise ConfigError(
                    f"policy {policy.metadata.name!r} is admit: true but no "
                    "KNOCK_ATTEST_SIGNER is configured to sign its images"
                )
            if policy.spec.admit and self.gate is None:
                # Only a judged image is admitted (ADR 0072), and only the gate hands over
                # the report it was judged on.
                raise ConfigError(
                    f"policy {policy.metadata.name!r} is admit: true, which needs a verdict "
                    "per image: write the plan with --plan-out, have it judged, then apply it "
                    "with --apply-plan"
                )
            if self.attestor is None and (
                policy.spec.declarations is not None
                or any(imp.declarations is not None for imp in policy.spec.imports)
            ):
                # Declarations live in a signed statement only: unsigned, they would go nowhere.
                raise ConfigError(
                    f"policy {policy.metadata.name!r} declares `declarations` but no "
                    "KNOCK_ATTEST_SIGNER is configured to sign them"
                )
            # Configure the source registry's TLS/auth (from the roster) before listing its tags —
            # a plain-HTTP or custom-CA source registry otherwise fails the plan-phase `tag ls`.
            # Sources not in the roster (public upstreams like docker.io) keep ambient HTTPS config.
            src_repo = _source_repo(policy)
            src_match = match_registry_by_host(src_repo, self.roster)
            with plan_failures(self.tracer, policy=policy.metadata.name, image=src_repo):
                if src_match is not None:
                    ensure_registry_session(self.registry, src_match[1], self.logged_in)
                # Drop the referrers-tag-schema fallbacks the same way (see the destination walk):
                # a `sha256-<digest>` tag is a referrer manifest, never an image to mirror.
                src_tags = [
                    t for t in self.registry.list_tags(src_repo) if not is_referrers_fallback_tag(t)
                ]
            policy_plans: list[_Plan] = []
            for resolved in resolve_imports(policy.spec):
                expanded = expand_import(resolved, src_tags)
                for v in expanded.variants:
                    validate_transform_steps(v.transform)
                    validate_transform_steps(v.remediate, role="remediate", preceding=v.transform)
                transforms = {
                    v.name: _resolve_transform(v.transform, self.ca_certs, self.package_mirrors)
                    for v in expanded.variants
                    if v.transform
                }
                remediations = {
                    v.name: _resolve_remediation(v.remediate, self.ca_certs, self.package_mirrors)
                    for v in expanded.variants
                    if v.remediate
                }
                for dest in resolved.destinations or []:
                    _name, cfg = resolve_registry(dest.registry, self.roster)
                    dest_repo = f"{cfg.host}/{dest.project}/{dest.repository}"
                    if self.staging is not None and self.staging.config.host == cfg.host:
                        # Holding an image where consumers pull is not holding it.
                        raise ConfigError(
                            f"the staging registry {cfg.host!r} is also a destination of "
                            f"policy {policy.metadata.name!r}"
                        )
                    policy_plans.append(
                        _Plan(
                            policy=policy,
                            expanded=expanded,
                            dest_repo=dest_repo,
                            config=cfg,
                            transforms=transforms,
                            remediations=remediations,
                        )
                    )
                    for variant in expanded.variants:
                        for alias_name, target in variant.aliases.items():
                            alias_entries.append(
                                AliasTarget(
                                    dest_repo=dest_repo,
                                    alias=alias_name + variant.suffix,
                                    target=target + variant.suffix,
                                )
                            )
            plans.append((policy, policy_plans))
        # Assign, never append: a second `plan` call replaces the batch rather than
        # silently doubling the work a later `apply` would do.
        self._plans = plans
        return alias_entries

    def apply(
        self, *, reporter: Reporter, executor: ThreadPoolExecutor | None
    ) -> list[PolicyReport]:
        if self._plans is None:
            # A driver that applies a batch it never planned would report a clean
            # empty run — silently placing nothing. Loud instead.
            raise InternalError("RegistryPlanner.apply called before plan")
        if self.gate is not None and self.gate.approved is not None and self.staging is None:
            # Before the first operation: a rebuilt image whose behavior changed is only ever
            # placed through staging and promote. Refusing part of a plan would leave the
            # operator to work out what ran, so the whole plan is refused, once.
            offending = behavior_altering_builds(
                self.gate.operations,
                [
                    (policy.metadata.name, plan.dest_repo, plan.expanded)
                    for policy, plans in self._plans
                    for plan in plans
                ],
            )
            if offending:
                named = ", ".join(f"import '{imp}' ({step})" for imp, step in offending)
                raise UnstagedBehaviorChangeError(
                    f"the plan holds a rebuild whose transform alters behavior: {named}; "
                    "apply it with --stage-to so an evaluator judges the rebuilt image first"
                )
        policy_reports: list[PolicyReport] = []
        for policy, policy_plans in self._plans:
            source_ref = _source_repo(policy)
            reporter.policy_started(policy.metadata.name, source_ref)
            try:
                targets: list[TargetReport] = []
                for plan in policy_plans:
                    cfg = plan.config
                    with plan_failures(
                        self.tracer,
                        policy=policy.metadata.name,
                        image=source_ref,
                        destination=plan.dest_repo,
                    ):
                        ensure_registry_session(self.registry, cfg, self.logged_in)
                        if self.staging is not None:
                            ensure_registry_session(
                                self.registry, self.staging.config, self.logged_in
                            )
                    targets.append(
                        _apply_plan(
                            plan,
                            registry=self.registry,
                            builder=self.builder,
                            label_prefix=self.label_prefix,
                            build_platform=self.build_platform,
                            work_dir=self.work_dir,
                            now=self.now,
                            dry_run_tags=self.dry_run_tags,
                            dry_run_deletions=self.dry_run_deletions,
                            deletion_mode=self.deletion_mode,
                            reporter=reporter,
                            policy_name=policy.metadata.name,
                            executor=executor,
                            attestor=self.attestor,
                            attest_builder_id=self.attest_builder_id,
                            sbom_generator=self.sbom_generator,
                            sbom_formats=self.sbom_formats,
                            retention_global=self.retention_global,
                            gate=self.gate,
                            staging=self.staging,
                            tracer=self.tracer,
                        )
                    )
                all_ops = [op for t in targets for v in t.variants for op in v.operations] + [
                    op for t in targets for op in t.operations
                ]
                totals = merge_counts([t.totals for t in targets])
                reporter.policy_completed(policy.metadata.name, totals)
                policy_reports.append(
                    PolicyReport(
                        name=policy.metadata.name,
                        source=source_ref,
                        status=node_status(all_ops),
                        error=None,
                        totals=totals,
                        targets=targets,
                    )
                )
            except Exception as exc:
                info = ErrorInfo(
                    type=type(exc).__name__, message=str(exc), exit_code=exit_code_for(exc)
                )
                reporter.policy_failed(policy.metadata.name, info)
                policy_reports.append(
                    PolicyReport(
                        name=policy.metadata.name,
                        source=source_ref,
                        status="failed",
                        error=info,
                        totals=Counts(),
                        targets=[],
                    )
                )

        return policy_reports
