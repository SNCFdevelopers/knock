from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from knock.adapters.command_usage import CommandUsageAdapter
from knock.domain.lifecycle import MarkIdentity
from knock.errors import UsageOracleError
from knock.ports.usage_oracle import UsageQuery


def _query() -> UsageQuery:
    return UsageQuery(
        digest="sha256:abc",
        image_ref="harbor.example/lib/redis:7.2",
        identity=MarkIdentity(policy="redis", import_="v7", variant="default"),
        since=datetime(2026, 5, 29, tzinfo=UTC),
    )


def test_seen_maps_to_last_seen_and_sends_query_json(
    fake_bin_path: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    log = tmp_path / "oracle.log"
    monkeypatch.setenv("FAKE_ORACLE_SCENARIO", "seen")
    monkeypatch.setenv("FAKE_ORACLE_LOG", str(log))
    adapter = CommandUsageAdapter(str(fake_bin_path / "oracle"))

    obs = adapter.last_prod_usage(_query())

    assert obs.last_seen == datetime(2026, 6, 10, tzinfo=UTC)
    sent = json.loads(log.read_text().strip())
    assert sent == {
        "digest": "sha256:abc",
        "image_ref": "harbor.example/lib/redis:7.2",
        "identity": {"policy": "redis", "import": "v7", "variant": "default"},
        "since": "2026-05-29T00:00:00+00:00",
    }


def test_not_seen_maps_to_none(fake_bin_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_ORACLE_SCENARIO", "not-seen")
    adapter = CommandUsageAdapter(str(fake_bin_path / "oracle"))
    assert adapter.last_prod_usage(_query()).last_seen is None


def test_nonzero_exit_raises(fake_bin_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_ORACLE_SCENARIO", "fail")
    adapter = CommandUsageAdapter(str(fake_bin_path / "oracle"))
    with pytest.raises(UsageOracleError):
        adapter.last_prod_usage(_query())


def test_garbage_stdout_raises(fake_bin_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAKE_ORACLE_SCENARIO", "garbage")
    adapter = CommandUsageAdapter(str(fake_bin_path / "oracle"))
    with pytest.raises(UsageOracleError):
        adapter.last_prod_usage(_query())


def _answer(tmp_path: Path, stdout: str) -> CommandUsageAdapter:
    script = tmp_path / "oracle"
    script.write_text(f"#!/usr/bin/env sh\ncat >/dev/null\nprintf '%s\\n' '{stdout}'\n")
    script.chmod(0o755)
    return CommandUsageAdapter(str(script))


@pytest.mark.parametrize(
    ("stdout", "message"),
    [
        ("[]", "Input should be an object"),
        ('{"last_seen":""}', "last_seen: Value error"),
        ('{"last_seen":"yesterday"}', "last_seen: Value error"),
        ('{"last_seen":1718000000}', "last_seen: Input should be a valid datetime"),
        ('{"last_seen":null,"detail":3}', "detail: Input should be a valid string"),
    ],
)
def test_an_answer_off_the_published_schema_raises(
    tmp_path: Path, stdout: str, message: str
) -> None:
    with pytest.raises(UsageOracleError, match=message):
        _answer(tmp_path, stdout).last_prod_usage(_query())


def test_an_absent_last_seen_means_unseen_and_extra_keys_are_kept_out(tmp_path: Path) -> None:
    obs = _answer(tmp_path, '{"detail":"none","source":"datadog"}').last_prod_usage(_query())
    assert obs.last_seen is None
    assert obs.detail == "none"
