from __future__ import annotations

import json

from knock.domain.attestation import (
    DEFAULT_BUILDER_ID,
    DEPENDENCY_PREDICATE_TYPE,
    PROVENANCE_PREDICATE_TYPE,
    PUBLIC_FULCIO_URL,
    PUBLIC_REKOR_URL,
    SIGNING_CONFIG_MEDIA_TYPE,
    STATEMENT_TYPE,
    TRANSFORM_BUILD_TYPE,
    build_lineage_statement,
    build_signing_config,
    dependency_predicate_json_schema,
    lineage_predicate_type,
    source_uri,
    transform_provenance_json_schema,
)


def _statement(**overrides: object) -> dict:
    args: dict = {
        "subject_name": "reg.local/hardened/redis:7.2.5",
        "subject_digest": "sha256:out123",
        "policy": "redis-hardened",
        "import_name": "v7",
        "variant": "default",
        "source": "docker.io/library/redis",
        "source_digest": "sha256:src",
        "builder_id": "https://knock.example/builders/main",
        "created": "2026-06-11T00:00:00+00:00",
        "transform_version": "sha256:tv",
        "steps": [("injectCA", {"certs": ["corp"]}), ("rewritePackageSources", {"mirror": "corp"})],
        "transformed": True,
    }
    args.update(overrides)
    return build_lineage_statement(**args)


def _copy() -> dict:
    return _statement(
        subject_name="reg.local/mirror/redis:7.2.5",
        subject_digest="sha256:src",
        policy="redis-mirror",
        transform_version="",
        steps=[],
        transformed=False,
        source_tag="7.2.5",
    )


def test_a_rebuild_is_signed_as_slsa_provenance_v1() -> None:
    s = _statement()
    assert s["_type"] == STATEMENT_TYPE == "https://in-toto.io/Statement/v1"
    assert s["predicateType"] == PROVENANCE_PREDICATE_TYPE == "https://slsa.dev/provenance/v1"
    bd = s["predicate"]["buildDefinition"]
    assert bd["buildType"] == TRANSFORM_BUILD_TYPE == "https://knock.dev/buildtypes/transform/v1"


def test_a_copy_is_signed_as_slsa_dependency_ingestion() -> None:
    s = _copy()
    assert s["predicateType"] == DEPENDENCY_PREDICATE_TYPE == "https://slsa.dev/dependency/v1"
    assert s["predicate"] == {
        "ingestor": {"id": "https://knock.example/builders/main", "name": "knock"},
        "ingestionPlatform": {"id": "https://knock.dev"},
        "upstream": {
            "registry": "oci://docker.io",
            "name": "library/redis",
            "version": "7.2.5",
            "digest": {"sha256": "src"},
        },
        "ingestion": {
            "timestamp": "2026-06-11T00:00:00+00:00",
            "path": "oci://reg.local/mirror/redis:7.2.5",
        },
        "knock": {"policy": "redis-mirror", "import": "v7", "variant": "default"},
    }


def test_a_copy_without_builder_id_names_the_default_ingestor() -> None:
    s = build_lineage_statement(
        subject_name="r/x:1",
        subject_digest="sha256:o",
        policy="p",
        import_name="i",
        variant="default",
        source="ghcr.io/o/x",
        source_digest="sha256:s",
        builder_id="",
        created="t",
        transform_version="",
        steps=[],
        transformed=False,
    )
    assert s["predicate"]["ingestor"]["id"] == DEFAULT_BUILDER_ID
    assert s["predicate"]["upstream"]["registry"] == "oci://ghcr.io"


def test_lineage_predicate_type_follows_transformed() -> None:
    assert lineage_predicate_type(transformed=True) == PROVENANCE_PREDICATE_TYPE
    assert lineage_predicate_type(transformed=False) == DEPENDENCY_PREDICATE_TYPE


def test_subject_is_output_digest_in_intoto_shape() -> None:
    [subject] = _statement()["subject"]
    assert subject["name"] == "reg.local/hardened/redis:7.2.5"
    # in-toto subject digest is {algo: hex}, NOT the "sha256:hex" string form
    assert subject["digest"] == {"sha256": "out123"}


def test_external_parameters_carry_what_the_operator_asked_for() -> None:
    params = _statement()["predicate"]["buildDefinition"]["externalParameters"]
    assert params == {
        "policy": "redis-hardened",
        "import": "v7",  # public spelling, via alias (mirrors io.knock.import)
        "variant": "default",
        "steps": [
            {"name": "injectCA", "params": {"certs": ["corp"]}},
            {"name": "rewritePackageSources", "params": {"mirror": "corp"}},
        ],
    }


def test_internal_parameters_carry_the_transform_version() -> None:
    bd = _statement()["predicate"]["buildDefinition"]
    assert bd["internalParameters"] == {"transformVersion": "sha256:tv"}


def test_the_source_is_the_one_resolved_dependency() -> None:
    bd = _statement()["predicate"]["buildDefinition"]
    assert bd["resolvedDependencies"] == [
        {"uri": "oci://docker.io/library/redis", "digest": {"sha256": "src"}, "name": "source"}
    ]


def test_source_uri_keeps_a_scheme_it_already_has() -> None:
    assert source_uri("docker.io/library/redis") == "oci://docker.io/library/redis"
    assert source_uri("oci://reg.local/x") == "oci://reg.local/x"


def test_run_details_carry_the_builder_and_the_time() -> None:
    rd = _statement()["predicate"]["runDetails"]
    assert rd == {
        "builder": {"id": "https://knock.example/builders/main"},
        "metadata": {"startedOn": "2026-06-11T00:00:00+00:00"},
    }


def test_a_blank_builder_id_falls_back_on_a_default_since_slsa_requires_one() -> None:
    rd = _statement(builder_id="")["predicate"]["runDetails"]
    assert rd["builder"]["id"] == DEFAULT_BUILDER_ID


def test_no_steps_yields_empty_list() -> None:
    s = _statement(steps=[], remediation=([("upgradePackages", {})], "e"))
    assert s["predicate"]["buildDefinition"]["externalParameters"]["steps"] == []


def test_bare_digest_without_algo_prefix_assumed_sha256() -> None:
    s = _statement(subject_digest="barehex")
    assert s["subject"][0]["digest"] == {"sha256": "barehex"}


def test_statements_are_json_serializable() -> None:
    json.dumps(_statement())  # must not raise
    json.dumps(_copy())


def test_published_schemas_document_the_public_spellings() -> None:
    prov = transform_provenance_json_schema()
    json.dumps(prov)
    assert set(prov["required"]) == {"buildDefinition", "runDetails"}
    dep = dependency_predicate_json_schema()
    json.dumps(dep)
    assert set(dep["required"]) == {
        "ingestor",
        "ingestionPlatform",
        "upstream",
        "ingestion",
        "knock",
    }


def test_signing_config_empty_is_air_gapped() -> None:
    cfg = build_signing_config(fulcio_url="", rekor_url="", operator="knock")
    assert cfg == {
        "mediaType": SIGNING_CONFIG_MEDIA_TYPE,
        "rekorTlogConfig": {},
        "tsaConfig": {},
    }
    assert SIGNING_CONFIG_MEDIA_TYPE == "application/vnd.dev.sigstore.signingconfig.v0.2+json"


def test_signing_config_rekor_adds_tlog_service() -> None:
    cfg = build_signing_config(fulcio_url="", rekor_url="https://rekor.corp", operator="knock")
    assert cfg["rekorTlogUrls"] == [
        {
            "url": "https://rekor.corp",
            "majorApiVersion": 1,
            "validFor": {"start": "1970-01-01T00:00:00Z"},
            "operator": "knock",
        }
    ]
    assert cfg["rekorTlogConfig"] == {"selector": "ANY"}
    assert "caUrls" not in cfg


def test_signing_config_fulcio_adds_ca_service() -> None:
    cfg = build_signing_config(fulcio_url="https://fulcio.corp", rekor_url="", operator="acme")
    assert cfg["caUrls"] == [
        {
            "url": "https://fulcio.corp",
            "majorApiVersion": 1,
            "validFor": {"start": "1970-01-01T00:00:00Z"},
            "operator": "acme",
        }
    ]
    assert "rekorTlogUrls" not in cfg
    assert cfg["rekorTlogConfig"] == {}


def test_signing_config_both_services_present() -> None:
    cfg = build_signing_config(
        fulcio_url="https://fulcio.corp",
        rekor_url="https://rekor.corp",
        operator="knock",
    )
    assert "caUrls" in cfg
    assert "rekorTlogUrls" in cfg
    assert cfg["rekorTlogConfig"] == {"selector": "ANY"}


def test_keyless_signing_config_never_names_public_sigstore_without_the_opt_in() -> None:
    cfg = build_signing_config(fulcio_url="", rekor_url="", operator="knock", keyless=True)
    assert "caUrls" not in cfg
    assert "rekorTlogUrls" not in cfg


def test_keyless_signing_config_opt_in_fills_blank_urls_with_public_sigstore() -> None:
    cfg = build_signing_config(
        fulcio_url="", rekor_url="", operator="knock", keyless=True, public_sigstore=True
    )
    assert PUBLIC_FULCIO_URL == "https://fulcio.sigstore.dev"
    assert PUBLIC_REKOR_URL == "https://rekor.sigstore.dev"
    assert cfg["caUrls"] == [
        {
            "url": PUBLIC_FULCIO_URL,
            "majorApiVersion": 1,
            "validFor": {"start": "1970-01-01T00:00:00Z"},
            "operator": "knock",
        }
    ]
    assert cfg["rekorTlogUrls"] == [
        {
            "url": PUBLIC_REKOR_URL,
            "majorApiVersion": 1,
            "validFor": {"start": "1970-01-01T00:00:00Z"},
            "operator": "knock",
        }
    ]
    assert cfg["rekorTlogConfig"] == {"selector": "ANY"}


def test_keyless_signing_config_explicit_urls_win_over_public_defaults() -> None:
    cfg = build_signing_config(
        fulcio_url="https://fulcio.corp",
        rekor_url="https://rekor.corp",
        operator="knock",
        keyless=True,
        public_sigstore=True,
    )
    assert [s["url"] for s in cfg["caUrls"]] == ["https://fulcio.corp"]
    assert [s["url"] for s in cfg["rekorTlogUrls"]] == ["https://rekor.corp"]


def test_keyless_signing_config_opt_in_fills_only_the_blank_url() -> None:
    ca_only = build_signing_config(
        fulcio_url="https://fulcio.corp",
        rekor_url="",
        operator="knock",
        keyless=True,
        public_sigstore=True,
    )
    assert [s["url"] for s in ca_only["caUrls"]] == ["https://fulcio.corp"]
    assert [s["url"] for s in ca_only["rekorTlogUrls"]] == [PUBLIC_REKOR_URL]

    tlog_only = build_signing_config(
        fulcio_url="",
        rekor_url="https://rekor.corp",
        operator="knock",
        keyless=True,
        public_sigstore=True,
    )
    assert [s["url"] for s in tlog_only["caUrls"]] == [PUBLIC_FULCIO_URL]
    assert [s["url"] for s in tlog_only["rekorTlogUrls"]] == ["https://rekor.corp"]


def test_keyed_signers_keep_the_air_gapped_empty_config_and_contact_nothing() -> None:
    """Regression guard: the public-Sigstore opt-in must NOT leak into kms/key.

    Those signers already hold a key and need no CA; an air-gapped deployment
    depends on knock reaching out to nothing. Delete the ``keyless`` condition in
    ``build_signing_config`` and this test fails — that is exactly its job.
    """
    cfg = build_signing_config(
        fulcio_url="", rekor_url="", operator="knock", keyless=False, public_sigstore=True
    )
    assert "caUrls" not in cfg
    assert "rekorTlogUrls" not in cfg
    assert cfg == {
        "mediaType": SIGNING_CONFIG_MEDIA_TYPE,
        "rekorTlogConfig": {},
        "tsaConfig": {},
    }


def test_an_unremediated_rebuild_has_no_remediation_key() -> None:
    params = _statement()["predicate"]["buildDefinition"]["externalParameters"]
    assert "remediation" not in params


def test_a_remediation_is_recorded_apart_from_the_transform_steps() -> None:
    s = _statement(
        transform_version="",
        steps=[],
        remediation=([("upgradePackages", {})], "20261016T020000Z"),
    )
    p = s["predicate"]["buildDefinition"]["externalParameters"]
    assert p["steps"] == []
    assert p["remediation"] == {
        "steps": [{"name": "upgradePackages", "params": {}}],
        "epoch": "20261016T020000Z",
    }


def test_a_skipped_remediation_step_is_recorded_with_the_source_user() -> None:
    s = _statement(
        steps=[],
        remediation=([], "e"),
        remediation_skipped=[("setUser", "source-not-root", "redis")],
    )
    p = s["predicate"]["buildDefinition"]["externalParameters"]
    assert p["remediation"]["skipped"] == [
        {"name": "setUser", "reason": "source-not-root", "sourceUser": "redis"}
    ]


def test_signing_config_for_a_rekor_v2_log_with_a_timestamp_authority() -> None:
    cfg = build_signing_config(
        fulcio_url="https://fulcio.corp",
        rekor_url="https://rekor.corp",
        operator="knock",
        keyless=True,
        rekor_api_version=2,
        tsa_url="https://tsa.corp/api/v1/timestamp",
    )
    assert cfg["rekorTlogUrls"][0]["majorApiVersion"] == 2
    assert cfg["caUrls"][0]["majorApiVersion"] == 1
    assert cfg["tsaUrls"] == [
        {
            "url": "https://tsa.corp/api/v1/timestamp",
            "majorApiVersion": 1,
            "validFor": {"start": "1970-01-01T00:00:00Z"},
            "operator": "knock",
        }
    ]
    assert cfg["tsaConfig"] == {"selector": "ANY"}
