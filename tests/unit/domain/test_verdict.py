from __future__ import annotations

from datetime import UTC, datetime

import pytest

from knock.domain.admission_report import REPORT_PREDICATE_TYPE
from knock.domain.verdict import (
    VSA_PREDICATE_TYPE,
    VerdictDescriptor,
    admission_mismatch,
    build_verdict_statement,
    canonical_digest,
    cites,
    latest_verdict,
    read_verdicts,
    report_policy,
    report_tier,
    report_verdict,
    report_versions,
    resource_uri,
    scan_verdict,
    tier_level,
    verdict_json_schema,
)

NOW = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
DIGEST = "sha256:" + "a" * 64
RULESET = "sha256:" + "e" * 64
SOURCE = "sha256:" + "d" * 64
REPORT = {
    "version": "0.46.0",
    "request": {"digest": DIGEST, "timestamp": "2026-12-19T23:00:00+00:00"},
    "producers": {
        "analyzer:cve": {"tool": "grype", "tool_version": "0.87.0"},
        "analyzer:sbom": {"tool": "syft", "tool_version": "1.20.0"},
        "analyzer:size": {"depends_on": "image"},
    },
    "playbooks": [
        {
            "playbook_name": "standard",
            "ruleset_hash": RULESET,
            "source": {"uri": "oci://reg/playbooks/standard:1", "digest": SOURCE, "signer": None},
            "tier": "Gold",
        }
    ],
}


def _verdict(report=REPORT, **over):
    kw = dict(
        report=report,
        result="PASSED",
        repository="reg.local/team/app",
        digest=DIGEST,
        verifier_id="knock://admission",
        now=NOW,
    )
    kw.update(over)
    return report_verdict(**kw)


def test_admission_verdict_maps_the_report_onto_vsa_fields() -> None:
    vsa = build_verdict_statement(
        subject_name="reg.local/team/app:1", subject_digest=DIGEST, verdict=_verdict()
    )
    assert vsa["predicateType"] == VSA_PREDICATE_TYPE
    assert vsa["subject"] == [{"name": "reg.local/team/app:1", "digest": {"sha256": "a" * 64}}]
    p = vsa["predicate"]
    assert p["verifier"] == {
        "id": "knock://admission",
        "version": {"regis": "0.46.0", "grype": "0.87.0", "syft": "1.20.0"},
    }
    assert p["timeVerified"] == "2026-12-19T23:00:00+00:00"  # the analysis, not the admission
    assert p["resourceUri"] == f"oci://reg.local/team/app@{DIGEST}"
    assert p["policy"] == {
        "uri": "oci://reg/playbooks/standard:1",
        "digest": {"sha256": "d" * 64},
        "name": "standard",
    }
    assert p["inputAttestations"] == [
        {"name": REPORT_PREDICATE_TYPE, "digest": {"sha256": canonical_digest(REPORT)}}
    ]
    assert p["verificationResult"] == "PASSED"
    assert p["verifiedLevels"] == ["REGIS_TIER_GOLD"]


def test_the_report_attestation_is_named_when_the_signer_reports_it() -> None:
    (report,) = _verdict(report_attestation="sha256:" + "b" * 64).input_attestations
    assert report.uri == "oci://reg.local/team/app@sha256:" + "b" * 64


def test_a_local_playbook_is_named_by_its_ruleset_hash() -> None:
    local = {**REPORT, "playbooks": [{"playbook_name": "standard", "ruleset_hash": RULESET}]}
    assert report_policy(local) == VerdictDescriptor(digest={"sha256": "e" * 64}, name="standard")
    assert _verdict(local).verified_levels == []


@pytest.mark.parametrize(
    "playbooks",
    [
        None,
        [],
        {},
        [None],
        [{}],
        [{"ruleset_hash": "md5:x"}],
        [{"source": {"uri": "oci://p", "digest": "bad"}}],
    ],
)
def test_a_report_without_its_playbook_cannot_back_a_verdict(playbooks) -> None:
    report = {**REPORT, "playbooks": playbooks}
    assert report_policy(report) is None
    assert "playbook" in (admission_mismatch(report, DIGEST) or "")
    with pytest.raises(ValueError, match="playbook"):
        _verdict(report)


def test_admission_mismatch_keeps_the_digest_check_first() -> None:
    assert admission_mismatch(REPORT, DIGEST) is None
    assert "judged" in (admission_mismatch(REPORT, "sha256:" + "0" * 64) or "")


def test_an_unreadable_report_time_falls_back_to_now() -> None:
    for request in ({"digest": DIGEST}, {"digest": DIGEST, "timestamp": "yesterday"}):
        assert _verdict({**REPORT, "request": request}).time_verified == NOW.isoformat()
    naive = {"digest": DIGEST, "timestamp": "2026-12-19T23:00:00"}
    assert _verdict({**REPORT, "request": naive}).time_verified == "2026-12-19T23:00:00+00:00"


def test_versions_skip_what_names_no_tool() -> None:
    assert report_versions({"producers": {"a": "x", "b": {"tool": "t"}}}) == {}
    assert report_versions({"producers": []}) == {}


def test_tier_prefers_the_stable_id() -> None:
    assert report_tier({"playbooks": [{"tier_id": "gold-1", "tier": "Gold"}]}) == "gold-1"
    assert report_tier({"playbooks": [{"tier": "Silver"}]}) == "Silver"
    assert report_tier({}) is None


def test_the_copies_at_the_top_of_a_report_are_not_read() -> None:
    copies = {"playbook": {"ruleset_hash": RULESET, "tier": "Gold"}, "tier": "Gold"}
    assert report_tier(copies) is None
    assert report_policy(copies) is None


def test_tier_levels_never_claim_an_slsa_level() -> None:
    assert tier_level("gold-1") == "REGIS_TIER_GOLD_1"
    assert not tier_level("slsa").startswith("SLSA_")


def test_scan_verdict_judges_the_threshold() -> None:
    vsa = scan_verdict(
        repository="reg/app",
        digest=DIGEST,
        verifier_id="knock://ci",
        scanner_name="",
        scanner_version="",
        fail_on="high",
        passed=False,
        scan_referrer="sha256:" + "c" * 64,
        now=NOW,
    )
    assert vsa.verification_result == "FAILED"
    assert vsa.policy.uri == "https://knock.dev/policies/fail-on/v1#high"
    assert vsa.verifier.version == {}
    assert vsa.input_attestations[0].name is None
    assert vsa.verified_levels == ["FAILED"]
    assert vsa.timestamp == NOW.isoformat()  # Kyverno orders every VSA of a digest together


def test_a_failed_verdict_claims_no_tier_and_keeps_the_age_of_its_findings() -> None:
    vsa = _verdict(result="FAILED")
    assert vsa.verification_result == "FAILED"
    assert vsa.verified_levels == ["FAILED"]
    assert vsa.time_verified == "2026-12-19T23:00:00+00:00"
    assert vsa.timestamp == NOW.isoformat()


def _read(result, timestamp=None, time_verified="2026-12-19T23:00:00+00:00"):
    vsa = {"timeVerified": time_verified, "verificationResult": result}
    (verdict,) = read_verdicts([vsa | ({"timestamp": timestamp} if timestamp else {})])
    return verdict


def test_the_last_verdict_signed_holds_whatever_the_age_of_its_findings() -> None:
    first = _read("PASSED", "2026-12-20T01:00:00+00:00", "2026-12-20T00:00:00+00:00")
    last = _read("FAILED", "2026-12-20T02:00:00")  # a naive time is read as UTC
    for order in ([first, last], [last, first]):
        assert latest_verdict(order) is last
    assert latest_verdict([]) is None


def test_a_refusal_holds_on_a_tie() -> None:
    passed, failed = (_read(r, "2026-12-20T01:00:00+00:00") for r in ("PASSED", "FAILED"))
    assert latest_verdict([failed, passed]) is failed
    assert latest_verdict([passed, failed]) is failed


def test_a_verdict_cites_its_report_with_the_playbook_it_applied() -> None:
    (verdict,) = read_verdicts([_verdict().model_dump(by_alias=True, exclude_none=True)])
    assert cites(verdict, REPORT)
    replayed = {**REPORT, "playbooks": [{**REPORT["playbooks"][0], "ruleset_hash": SOURCE}]}
    assert not cites(verdict, replayed)


def test_a_descriptor_names_something() -> None:
    with pytest.raises(ValueError, match="uri or a digest"):
        VerdictDescriptor(name="x")


def test_read_verdicts_drops_what_it_cannot_read() -> None:
    good = {"timeVerified": "2026-12-19T23:00:00", "verificationResult": "PASSED", "x": 1}
    out = read_verdicts([good, {"verificationResult": "PASSED"}, {"timeVerified": "t"}, 3])
    assert len(out) == 1 and out[0].time_verified.tzinfo is not None


def test_resource_uri_keeps_an_explicit_scheme() -> None:
    assert resource_uri("oci://reg/app", DIGEST) == f"oci://reg/app@{DIGEST}"


def test_schema_uses_the_vsa_field_names() -> None:
    props = verdict_json_schema()["properties"]
    assert {"timeVerified", "resourceUri", "verificationResult", "inputAttestations"} <= set(props)


# the second name is a SARIF tool named to pass for a regis report
@pytest.mark.parametrize("scanner_name", ["trivy", REPORT_PREDICATE_TYPE])
def test_a_reader_tells_what_knock_wrote_apart(scanner_name) -> None:
    scan = scan_verdict(
        repository="reg/app",
        digest=DIGEST,
        verifier_id="knock://ci",
        scanner_name=scanner_name,
        scanner_version="1",
        fail_on="high",
        passed=True,
        scan_referrer="sha256:" + "c" * 64,
        now=NOW,
    )
    written = [v.model_dump(by_alias=True, exclude_none=True) for v in (_verdict(), scan)]
    assert [(v.rests_on_regis, v.is_scan_threshold) for v in read_verdicts(written)] == [
        (True, False),
        (False, True),
    ]


def test_a_report_and_its_attestation_have_the_same_digest() -> None:
    # what cosign 3.1.3 gives back for the document it signed
    signed = {"cvss": 7, "big": 12345678901234567000, "deep": [{"n": 0, "ok": True}], "f": 0.1}
    report = {"cvss": 7.0, "big": 12345678901234567890, "deep": [{"n": -0.0, "ok": True}], "f": 0.1}
    assert canonical_digest(report) == canonical_digest(signed)
    assert canonical_digest(report) != canonical_digest({**report, "cvss": 7.1})
