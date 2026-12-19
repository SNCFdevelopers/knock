"""Build the in-toto Statement that signs knock's lineage of a placed image (#390).

The annotation stamp (`stamp.py`) is the cheap index card; this is the heavy,
signable record it points at. Pure — no httpx / subprocess / os.environ, like
stamp.py. The shapes are Pydantic models so their JSON Schema is derived, never
hand-written.

A rebuild is a build: knock signs it as **SLSA Provenance v1**, with its own build
type, so a verifier that reads SLSA (Kyverno, slsa-verifier, regis) reads the lineage
without a knock-specific schema. A copy is not a build: a provenance with an empty
build would tell such a verifier that the image was built. knock signs a copy as SLSA
Dependency Ingestion Provenance (`dependency/v1`, a SLSA working draft): the platform
that admitted a third-party artifact, from which upstream, when, and where it put it.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
# SLSA Provenance v1: the predicate a rebuild is signed in.
PROVENANCE_PREDICATE_TYPE = "https://slsa.dev/provenance/v1"
# knock's build type: what `externalParameters` and `internalParameters` hold. A
# project-branded vanity URI (the convention SLSA itself follows with slsa.dev): it
# needn't resolve, stays stable across repo moves, and names no deploying org.
TRANSFORM_BUILD_TYPE = "https://knock.dev/buildtypes/transform/v1"
# The predicate a copy is signed in: SLSA Dependency Ingestion Provenance (working
# draft, https://slsa.dev/spec/draft/dependency-provenance). Only its level-1 fields;
# the verdict is a separate VSA. Nothing is deployed: knock follows the draft.
DEPENDENCY_PREDICATE_TYPE = "https://slsa.dev/dependency/v1"
# `ingestionPlatform.id`: the software that admits; `ingestor.id` is the instance.
INGESTION_PLATFORM_ID = "https://knock.dev"
# The builder id a provenance carries when `KNOCK_ATTEST_BUILDER_ID` is blank: SLSA
# requires one. An operator names its own instance so a verifier can tell them apart.
DEFAULT_BUILDER_ID = "https://knock.dev/builders/unnamed"
# `resolvedDependencies[].name` of the image a rebuild derived from.
SOURCE_DEPENDENCY_NAME = "source"


def lineage_predicate_type(*, transformed: bool) -> str:
    """The predicate type knock signs a placed image's lineage in."""
    return PROVENANCE_PREDICATE_TYPE if transformed else DEPENDENCY_PREDICATE_TYPE


def source_uri(source: str) -> str:
    """`docker.io/library/redis` -> `oci://docker.io/library/redis` (a ResourceDescriptor uri)."""
    return source if "://" in source else f"oci://{source}"


def split_repository(source: str) -> tuple[str, str]:
    """`docker.io/library/redis` -> (`docker.io`, `library/redis`); knock always names the host."""
    host, _, name = source.partition("/")
    return host, name


class TransformStepFact(BaseModel):
    """One resolved hardening step as recorded in the provenance (name + params)."""

    model_config = ConfigDict(extra="forbid")

    name: str
    params: dict[str, Any] = Field(default_factory=dict)


class SkippedStepFact(BaseModel):
    """A declared remediation step the build left out, and why."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    name: str
    reason: str  # `source-not-root`: `setUser` repairs a root source only
    source_user: str = Field(alias="sourceUser")


class RemediationFact(BaseModel):
    """The remediation applied on the plan's order: its steps and the order's epoch."""

    model_config = ConfigDict(extra="forbid")

    steps: list[TransformStepFact]
    epoch: str
    # Absent unless a declared step was left out.
    skipped: list[SkippedStepFact] | None = None


class TransformParameters(BaseModel):
    """`externalParameters` of the `transform/v1` build type: what the operator asked for.

    `import` uses its public spelling (the same key as `io.knock.import`) via an alias.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    policy: str
    import_: str = Field(alias="import")
    variant: str
    steps: list[TransformStepFact] = Field(default_factory=list)
    # Absent unless the plan ordered this operation remediated. Kept apart from `steps`, so
    # `steps` is what `transformVersion` hashes and a remediation never moves it.
    remediation: RemediationFact | None = None


class TransformInternalParameters(BaseModel):
    """`internalParameters` of the `transform/v1` build type: what knock derived."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    # content hash of the resolved transform (== io.knock.transform.version)
    transform_version: str = Field(alias="transformVersion")


class ResourceDescriptor(BaseModel):
    """An in-toto ResourceDescriptor, as far as knock fills it."""

    model_config = ConfigDict(extra="forbid")

    uri: str
    digest: dict[str, str]
    name: str | None = None


class TransformBuildDefinition(BaseModel):
    """SLSA `buildDefinition` of a knock rebuild."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    build_type: str = Field(alias="buildType")
    external_parameters: TransformParameters = Field(alias="externalParameters")
    internal_parameters: TransformInternalParameters = Field(alias="internalParameters")
    resolved_dependencies: list[ResourceDescriptor] = Field(alias="resolvedDependencies")


class Builder(BaseModel):
    """SLSA `runDetails.builder`."""

    model_config = ConfigDict(extra="forbid")

    id: str


class BuildMetadata(BaseModel):
    """SLSA `runDetails.metadata`, as far as knock fills it."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    started_on: str = Field(alias="startedOn")  # RFC 3339: when knock ran the operation


class RunDetails(BaseModel):
    """SLSA `runDetails` of a knock rebuild."""

    model_config = ConfigDict(extra="forbid")

    builder: Builder
    metadata: BuildMetadata


class TransformProvenance(BaseModel):
    """A SLSA Provenance v1 predicate whose build type is knock's `transform/v1`.

    BuildKit's own provenance stays: it says how the layers were built; this one says
    why, and from which source.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    build_definition: TransformBuildDefinition = Field(alias="buildDefinition")
    run_details: RunDetails = Field(alias="runDetails")


class Ingestor(BaseModel):
    """`dependency/v1` `ingestor`: the knock instance that admitted the artifact."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str | None = None


class IngestionPlatform(BaseModel):
    """`dependency/v1` `ingestionPlatform`: the software that admits."""

    model_config = ConfigDict(extra="forbid")

    id: str


class UpstreamArtifact(BaseModel):
    """`dependency/v1` `upstream`: the artifact as its upstream registry publishes it."""

    model_config = ConfigDict(extra="forbid")

    registry: str  # `oci://<host>`
    name: str  # the repository path on that host, e.g. `library/redis`
    version: str  # the source tag
    digest: dict[str, str]  # the source digest, in-toto shape


class Ingestion(BaseModel):
    """`dependency/v1` `ingestion`: when, and where knock placed it."""

    model_config = ConfigDict(extra="forbid")

    timestamp: str  # RFC 3339
    path: str  # `oci://<destination repository>:<tag>`


class KnockIngestion(BaseModel):
    """knock's own facts on a copy. Consumers of the draft ignore unknown fields."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    policy: str
    import_: str = Field(alias="import")
    variant: str


class DependencyPredicate(BaseModel):
    """SLSA `dependency/v1` (draft), level-1 fields, plus knock's identity of the copy."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    ingestor: Ingestor
    ingestion_platform: IngestionPlatform = Field(alias="ingestionPlatform")
    upstream: UpstreamArtifact
    ingestion: Ingestion
    knock: KnockIngestion


def in_toto_digest(digest: str) -> dict[str, str]:
    """`sha256:abc` -> `{"sha256": "abc"}` (the in-toto subject digest shape)."""
    algo, sep, value = digest.partition(":")
    if not sep:
        return {"sha256": algo}  # no algo prefix -> assume sha256
    return {algo: value}


def build_lineage_statement(
    *,
    subject_name: str,
    subject_digest: str,
    policy: str,
    import_name: str,
    variant: str,
    source: str,
    source_digest: str,
    builder_id: str,
    created: str,
    transform_version: str,
    steps: list[tuple[str, dict[str, Any]]],
    transformed: bool,
    remediation: tuple[list[tuple[str, dict[str, Any]]], str] | None = None,
    remediation_skipped: list[tuple[str, str, str]] | None = None,
    source_tag: str = "",
) -> dict[str, Any]:
    """Assemble the in-toto Statement of a placed image's lineage.

    A rebuild (`transformed`) gets a SLSA Provenance v1; a copy gets `dependency/v1`,
    which has no build, so `transform_version` and the steps are not recorded.
    Pure: callers pass already-resolved facts. Returns a plain dict.
    """
    predicate: BaseModel
    if transformed:
        predicate = TransformProvenance.model_validate(
            {
                "buildDefinition": {
                    "buildType": TRANSFORM_BUILD_TYPE,
                    "externalParameters": {
                        "policy": policy,
                        "import": import_name,
                        "variant": variant,
                        "steps": [{"name": n, "params": p} for n, p in steps],
                        "remediation": (
                            None
                            if remediation is None
                            else {
                                "steps": [{"name": n, "params": p} for n, p in remediation[0]],
                                "epoch": remediation[1],
                                "skipped": [
                                    {"name": n, "reason": r, "sourceUser": u}
                                    for n, r, u in remediation_skipped
                                ]
                                if remediation_skipped
                                else None,
                            }
                        ),
                    },
                    "internalParameters": {"transformVersion": transform_version},
                    "resolvedDependencies": [
                        {
                            "uri": source_uri(source),
                            "digest": in_toto_digest(source_digest),
                            "name": SOURCE_DEPENDENCY_NAME,
                        }
                    ],
                },
                "runDetails": {
                    "builder": {"id": builder_id or DEFAULT_BUILDER_ID},
                    "metadata": {"startedOn": created},
                },
            }
        )
    else:
        host, name = split_repository(source)
        predicate = DependencyPredicate.model_validate(
            {
                "ingestor": {"id": builder_id or DEFAULT_BUILDER_ID, "name": "knock"},
                "ingestionPlatform": {"id": INGESTION_PLATFORM_ID},
                "upstream": {
                    "registry": f"oci://{host}",
                    "name": name,
                    "version": source_tag,
                    "digest": in_toto_digest(source_digest),
                },
                "ingestion": {"timestamp": created, "path": source_uri(subject_name)},
                "knock": {"policy": policy, "import": import_name, "variant": variant},
            }
        )
    return {
        "_type": STATEMENT_TYPE,
        "subject": [{"name": subject_name, "digest": in_toto_digest(subject_digest)}],
        "predicateType": lineage_predicate_type(transformed=transformed),
        # exclude_none: an unremediated rebuild carries no `remediation` key
        "predicate": predicate.model_dump(by_alias=True, exclude_none=True),
    }


def transform_provenance_json_schema() -> dict[str, Any]:
    """Published JSON Schema of a knock rebuild's provenance (build type `transform/v1`)."""
    return TransformProvenance.model_json_schema(by_alias=True)


def dependency_predicate_json_schema() -> dict[str, Any]:
    """Published JSON Schema of a copy's `dependency/v1` predicate, as knock fills it."""
    return DependencyPredicate.model_json_schema(by_alias=True)


# The OCI referrer artifactType cosign v3 attaches an attestation under. The use case
# lists referrers of this type to decide whether a mirror digest is already signed
# (idempotent backfill). ponytail: a present cosign bundle ⇒ "knock already signed
# this digest"; sufficient for idempotence — we do not pull + verify each referrer.
# Upgrade path if another tool attaches attestations to the same digests: attach a
# knock-owned marker referrer instead and match that.
COSIGN_ATTESTATION_ARTIFACT_TYPE = "application/vnd.dev.sigstore.bundle.v0.3+json"

# cosign v3 signing-config (schema v0.2). cosign v3 enables the signing-config by
# default and rejects the old --fulcio-url/--rekor-url/--tlog-upload flags, so
# Fulcio/Rekor must be expressed here. Pure: validFor.start is a constant epoch
# ("valid from the beginning") so no clock is needed.
SIGNING_CONFIG_MEDIA_TYPE = "application/vnd.dev.sigstore.signingconfig.v0.2+json"
_SIGNING_CONFIG_EPOCH = "1970-01-01T00:00:00Z"

# The public Sigstore instance — the CA and transparency log a blank keyless URL resolves
# to when the operator opted in. Only ever consulted for `keyless` (see build_signing_config).
PUBLIC_FULCIO_URL = "https://fulcio.sigstore.dev"
PUBLIC_REKOR_URL = "https://rekor.sigstore.dev"


def _signing_service(url: str, operator: str, api_version: int = 1) -> dict[str, Any]:
    return {
        "url": url,
        # Fulcio and the TSA speak v1; Rekor speaks v1 or v2 (tile-backed), as configured.
        "majorApiVersion": api_version,
        "validFor": {"start": _SIGNING_CONFIG_EPOCH},
        "operator": operator,
    }


def build_signing_config(
    *,
    fulcio_url: str,
    rekor_url: str,
    operator: str,
    keyless: bool = False,
    public_sigstore: bool = False,
    rekor_api_version: int = 1,
    tsa_url: str = "",
) -> dict[str, Any]:
    """Build a cosign v3 signing-config (schema v0.2) as a plain dict.

    A non-empty fulcio/rekor URL adds the corresponding service entry (keyless CA /
    transparency log). What a *blank* URL means is signer-dependent, and deliberately
    so — do not collapse the two branches:

    - ``keyless=False`` (the ``kms`` / ``key`` signers): empty stays empty. Those
      signers already hold a key, need no CA, and an air-gapped deployment depends on
      ``cosign attest --key …`` contacting no service at all.
    - ``keyless=True``: there is no key to fall back on, so a config naming no CA is
      not air-gapped — cosign v3 simply refuses it ("no fulcio URLs provided in
      signing config"). With ``public_sigstore`` each blank URL resolves to the public
      Sigstore instance; Rekor is filled alongside Fulcio because Sigstore keyless
      signing is transparency-log-backed: a CA with no log is a half-configuration.
      Without it, blank stays blank: the public log is readable by anyone and
      permanent, so it is never a silent default. ``AttestSettings`` refuses that
      combination before it gets here.
    """
    if keyless and public_sigstore:
        fulcio_url = fulcio_url or PUBLIC_FULCIO_URL
        rekor_url = rekor_url or PUBLIC_REKOR_URL
    config: dict[str, Any] = {
        "mediaType": SIGNING_CONFIG_MEDIA_TYPE,
        "rekorTlogConfig": {},
        "tsaConfig": {},
    }
    if fulcio_url:
        config["caUrls"] = [_signing_service(fulcio_url, operator)]
    if rekor_url:
        config["rekorTlogUrls"] = [_signing_service(rekor_url, operator, rekor_api_version)]
        config["rekorTlogConfig"] = {"selector": "ANY"}
    if tsa_url:
        # A Rekor v2 log records no signing time: keyless needs the timestamp to bound
        # the short-lived certificate (cosign refuses otherwise).
        config["tsaUrls"] = [_signing_service(tsa_url, operator)]
        config["tsaConfig"] = {"selector": "ANY"}
    return config
