from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from knock.domain.admission_report import REPORT_PREDICATE_TYPE
from knock.domain.verdict import FAIL_ON_POLICY_URI, read_verdicts
from knock.domain.verify import (
    IdentityRemap,
    Requirement,
    accepted_repositories,
    evaluate,
    parse_duration,
    parse_requirements,
)
from knock.errors import ConfigError


@pytest.mark.parametrize(
    "text,expected",
    [
        ("7d", timedelta(days=7)),
        ("12h", timedelta(hours=12)),
        ("30m", timedelta(minutes=30)),
        ("45s", timedelta(seconds=45)),
    ],
)
def test_parse_duration_units(text, expected):
    assert parse_duration(text) == expected


@pytest.mark.parametrize("bad", ["", "7", "7x", "d", "-3d", "1.5h"])
def test_parse_duration_rejects_garbage(bad):
    with pytest.raises(ConfigError):
        parse_duration(bad)


def test_parse_requirements_default_and_subset():
    assert parse_requirements("verdict") == {Requirement.verdict}
    assert parse_requirements("verdict,stamp,sbom") == {
        Requirement.verdict,
        Requirement.stamp,
        Requirement.sbom,
    }


def test_parse_requirements_rejects_unknown():
    with pytest.raises(ConfigError):
        parse_requirements("verdict,bogus")


NOW = datetime(2026, 6, 24, 12, 0, 0, tzinfo=UTC)


REPOSITORY = "reg.example/team/app"


def _eval(reqs, **kw):
    base = dict(
        stamp_present=False,
        sbom_present=False,
        verdicts=[],
        max_age=timedelta(days=7),
        now=NOW,
        repositories=(REPOSITORY,),
    )
    base.update(kw)
    return evaluate(requirements=reqs, **base)


def test_evaluate_reports_only_requested_requirements():
    report = _eval({Requirement.stamp}, stamp_present=True)
    assert [o.requirement for o in report.outcomes] == [Requirement.stamp]
    assert report.passed is True


def test_evaluate_stamp_absent_fails():
    report = _eval({Requirement.stamp}, stamp_present=False)
    assert report.passed is False
    assert report.outcomes[0].passed is False
    assert "stamp" in report.outcomes[0].detail


def test_evaluate_sbom_present_passes_absent_fails():
    assert _eval({Requirement.sbom}, sbom_present=True).passed is True
    assert _eval({Requirement.sbom}, sbom_present=False).passed is False


def test_evaluate_combines_requirements():
    report = _eval({Requirement.stamp, Requirement.sbom}, stamp_present=True, sbom_present=False)
    assert report.passed is False
    assert {o.requirement for o in report.outcomes} == {Requirement.stamp, Requirement.sbom}


REGIS = {"inputAttestations": [{"name": REPORT_PREDICATE_TYPE, "digest": {"sha256": "a"}}]}
SCAN = {
    "policy": {"uri": f"{FAIL_ON_POLICY_URI}#high"},
    "inputAttestations": [{"uri": "oci://reg/app@sha256:scan", "name": "trivy"}],
}


def _vsa(at, result="PASSED", levels=None, kind=REGIS, repository=REPOSITORY):
    (verdict,) = read_verdicts(
        [
            {
                "resourceUri": f"oci://{repository}@sha256:{'a' * 64}",
                "timeVerified": at,
                "verificationResult": result,
                "verifiedLevels": levels or [],
                "policy": {"uri": "oci://reg/playbooks/std"},
                **kind,
            }
        ]
    )
    return verdict


def test_verdict_fresh_and_passed():
    out = _eval({Requirement.verdict}, verdicts=[_vsa("2026-06-24T11:00:00+00:00")]).outcomes[0]
    assert out.passed is True and "PASSED" in out.detail


def test_verdict_names_the_tier_it_reached():
    v = _vsa("2026-06-24T11:00:00+00:00", levels=["REGIS_TIER_GOLD"])
    assert "REGIS_TIER_GOLD" in _eval({Requirement.verdict}, verdicts=[v]).outcomes[0].detail


def test_verdict_failed_fails():
    v = _vsa("2026-06-24T11:00:00+00:00", result="FAILED")
    out = _eval({Requirement.verdict}, verdicts=[v]).outcomes[0]
    assert out.passed is False and "FAILED" in out.detail


def test_verdict_fails_closed_when_none():
    out = _eval({Requirement.verdict}, verdicts=[]).outcomes[0]
    assert out.passed is False and "no verifiable verdict" in out.detail


def test_verdict_fails_when_older_than_max_age():
    out = _eval({Requirement.verdict}, verdicts=[_vsa("2026-06-01T00:00:00+00:00")]).outcomes[0]
    assert out.passed is False and "allowed" in out.detail


def test_verdict_newest_wins_both_ways():
    old_failed = _vsa("2026-06-20T00:00:00+00:00", result="FAILED")
    new_passed = _vsa("2026-06-24T11:30:00+00:00")
    assert _eval({Requirement.verdict}, verdicts=[old_failed, new_passed]).passed is True
    old_passed = _vsa("2026-06-20T00:00:00+00:00")
    new_failed = _vsa("2026-06-24T11:30:00+00:00", result="FAILED")
    assert _eval({Requirement.verdict}, verdicts=[old_passed, new_failed]).passed is False


def test_a_replayed_verdict_replaces_one_of_the_same_age_and_keeps_that_age():
    at = "2026-06-20T12:00:00+00:00"
    birth = _vsa(at, kind={**REGIS, "timestamp": "2026-06-20T12:05:00+00:00"})
    failed = _vsa(at, result="FAILED", kind={**REGIS, "timestamp": "2026-06-24T11:00:00+00:00"})
    passed = _vsa(at, kind={**REGIS, "timestamp": "2026-06-24T11:30:00+00:00"})
    assert _eval({Requirement.verdict}, verdicts=[failed, birth]).passed is False
    again = _eval({Requirement.verdict}, verdicts=[passed, failed, birth]).outcomes[0]
    assert again.passed is True and f"reached {4 * 24 * 3600}s ago" in again.detail


@pytest.mark.parametrize(
    ("requirement", "kind"), [(Requirement.verdict, REGIS), (Requirement.scan_threshold, SCAN)]
)
@pytest.mark.parametrize("field", ["timestamp", "timeVerified"])
def test_a_verdict_dated_in_the_future_is_refused(requirement, kind, field):
    def outcome(ahead):
        dates = {"timestamp": NOW.isoformat(), "timeVerified": NOW.isoformat()}
        dates[field] = (NOW + ahead).isoformat()
        vsa = _vsa(NOW.isoformat(), kind={**kind, **dates})
        return _eval({requirement}, verdicts=[vsa]).outcomes[0]

    late = outcome(timedelta(minutes=5, seconds=1))
    assert late.passed is False
    assert "in the future" in late.detail and f"{field} 2026-06-24T12:05:01" in late.detail
    # clocks that disagree: still accepted, and never a negative age
    near = outcome(timedelta(minutes=5))
    assert near.passed is True and "reached 0s ago" in near.detail


def test_a_future_verdict_is_refused_and_not_skipped():
    at = "2026-06-24T11:00:00+00:00"
    sound = _vsa(at, kind={**REGIS, "timestamp": at})
    for result in ("PASSED", "FAILED"):
        future = _vsa(at, result=result, kind={**REGIS, "timestamp": "2126-01-01T00:00:00+00:00"})
        out = _eval({Requirement.verdict}, verdicts=[future, sound]).outcomes[0]
        assert out.passed is False and f"{result} dated in the future" in out.detail


def test_parse_requirements_accepts_image_signature():
    assert parse_requirements("image-signature,stamp") == {
        Requirement.image_signature,
        Requirement.stamp,
    }


def test_image_signature_passes_only_when_signed():
    assert _eval({Requirement.image_signature}, image_signed=True).passed is True
    out = _eval({Requirement.image_signature}, image_signed=False).outcomes[0]
    assert out.passed is False and "image signature" in out.detail


def test_a_scan_threshold_is_not_a_verdict():
    scan = _vsa("2026-06-24T11:00:00+00:00", kind=SCAN)
    assert _eval({Requirement.verdict}, verdicts=[scan]).passed is False
    assert _eval({Requirement.scan_threshold}, verdicts=[scan]).passed is True


def test_a_verdict_is_not_a_scan_threshold():
    verdict = _vsa("2026-06-24T11:00:00+00:00")
    out = _eval({Requirement.scan_threshold}, verdicts=[verdict]).outcomes[0]
    assert out.passed is False and "no verifiable scan-threshold" in out.detail


def test_a_newer_scan_does_not_hide_a_failed_verdict():
    failed = _vsa("2026-06-24T10:00:00+00:00", result="FAILED")
    scan = _vsa("2026-06-24T11:00:00+00:00", kind=SCAN)
    report = _eval({Requirement.verdict, Requirement.scan_threshold}, verdicts=[failed, scan])
    assert {o.requirement: o.passed for o in report.outcomes} == {
        Requirement.verdict: False,
        Requirement.scan_threshold: True,
    }


@pytest.mark.parametrize("kind", [{}, {"policy": {"uri": f"{FAIL_ON_POLICY_URI}-other"}}])
def test_a_vsa_of_neither_kind_answers_neither(kind):
    vsa = _vsa("2026-06-24T11:00:00+00:00", kind=kind)
    report = _eval({Requirement.verdict, Requirement.scan_threshold}, verdicts=[vsa])
    assert [o.passed for o in report.outcomes] == [False, False]


# --- the repository a verdict names (#439) ---

OTHER = "reg.example/team/redis"


def test_a_verdict_that_names_another_repository_is_refused_with_both_names():
    for requirement, kind in (
        (Requirement.verdict, REGIS),
        (Requirement.scan_threshold, SCAN),
    ):
        v = _vsa("2026-06-24T11:00:00+00:00", kind=kind, repository=OTHER)
        out = _eval({requirement}, verdicts=[v]).outcomes[0]
        assert out.passed is False
        assert OTHER in out.detail and REPOSITORY in out.detail


def test_only_the_verdict_that_wins_has_to_name_the_repository():
    here = _vsa("2026-06-24T11:00:00+00:00")
    earlier = _vsa("2026-06-24T10:00:00+00:00", repository=OTHER)
    later = _vsa("2026-06-24T11:30:00+00:00", repository=OTHER)
    assert _eval({Requirement.verdict}, verdicts=[here, earlier]).passed is True
    assert _eval({Requirement.verdict}, verdicts=[here, later]).passed is False


def test_a_repository_whose_name_starts_the_same_is_another_one():
    v = _vsa("2026-06-24T11:00:00+00:00", repository=REPOSITORY + "-debug")
    assert _eval({Requirement.verdict}, verdicts=[v]).passed is False


@pytest.mark.parametrize("uri", [None, "", "reg.example/team/app@sha256:aa", "https://x/y@z"])
def test_a_verdict_that_names_no_repository_is_refused(uri):
    vsa = {"timeVerified": "2026-06-24T11:00:00Z", "verificationResult": "PASSED", **REGIS}
    (v,) = read_verdicts([vsa if uri is None else {**vsa, "resourceUri": uri}])
    out = _eval({Requirement.verdict}, verdicts=[v]).outcomes[0]
    assert out.passed is False and "names no repository" in out.detail


def test_without_a_remap_only_the_name_read_is_accepted():
    assert accepted_repositories(REPOSITORY, []) == (REPOSITORY,)


def test_a_replica_also_accepts_the_name_its_prefix_stands_for():
    remaps = [IdentityRemap(prefix="mirror.example:5000/cache", signed_prefix="reg.example")]
    assert accepted_repositories("mirror.example:5000/cache/team/app", remaps) == (
        "mirror.example:5000/cache/team/app",
        "reg.example/team/app",
    )
    # A prefix stops at a `/`, and may be the whole repository.
    assert accepted_repositories("mirror.example:5000/cached/app", remaps) == (
        "mirror.example:5000/cached/app",
    )
    whole = [IdentityRemap(prefix="mirror.example/redis", signed_prefix="reg.example/lib/redis")]
    assert "reg.example/lib/redis" in accepted_repositories("mirror.example/redis", whole)


@pytest.mark.parametrize(
    "bad", ["", "reg.example/", "oci://reg.example", "reg.example/app:1", "reg.example/a@sha256:b"]
)
def test_a_remap_takes_repository_prefixes_only(bad):
    with pytest.raises(ValidationError):
        IdentityRemap(prefix=bad, signed_prefix="reg.example")
    with pytest.raises(ValidationError):
        IdentityRemap(prefix="reg.example", signed_prefix=bad)
