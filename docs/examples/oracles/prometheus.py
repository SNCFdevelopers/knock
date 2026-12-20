#!/usr/bin/env python3
"""Reference usage oracle over Prometheus and kube-state-metrics (KNOCK_USAGE_ORACLE_CMD).

Contract (knock/adapters/command_usage.py): a JSON query on stdin,
`{"digest", "image_ref", "identity", "since"}`; one JSON object on stdout,
`{"last_seen": <ISO-8601> | null, "detail": str}`; exit 0 to answer, anything else is a failure
that knock purge reads as "in use" and uske census counts as unknown.

What counts as "seen": a `kube_pod_container_info` series whose `image_id` label names the image,
between `since` and now. kube-state-metrics copies `image_id` from the pod's
`status.containerStatuses[].imageID`, which the kubelet takes from the runtime. With containerd
that is the image's first repo digest, and an image pulled both by tag and by platform digest
carries both (checked on containerd 2 in a kind node, 2026-12-20). So the index digest knock
passes in is not enough: this oracle also matches every platform manifest of that index, read
from the registry with `regctl`.

Fail closed: no `kube_pod_container_info` at all in the window, or a history that starts after
`since`, is an error, never "unseen". A missing exporter must not read as an idle fleet.

Environment:
  PROMETHEUS_URL           base URL of the Prometheus (or Thanos, Mimir) HTTP API, required
  PROMETHEUS_BEARER_TOKEN  sent as `Authorization: Bearer`, optional
  ORACLE_MATCHERS          extra label matchers for "prod", e.g. `cluster=~"prod-.*"`, optional
  ORACLE_STEP              subquery resolution, default `5m`; also the precision of last_seen
  ORACLE_REGCTL            the regctl binary, default `regctl`

Requires python3 and regctl, both in the knock runtime image.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import UTC, datetime

DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
INDEX_TYPES = {
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
}
STEP_UNITS = {"s": 1, "m": 60, "h": 3600}


class OracleError(Exception):
    pass


def repository(image_ref: str) -> str:
    """`host/path/repo:tag` or `host/path/repo@digest` -> `host/path/repo`."""
    name = image_ref.split("@", 1)[0]
    slash = name.rfind("/")
    colon = name.rfind(":")
    return name[:colon] if colon > slash else name


def platform_digests(repo: str, digest: str, regctl: str) -> list[str]:
    """The manifests an index lists, or nothing when the digest is a single manifest."""
    try:
        r = subprocess.run(  # noqa: S603
            [regctl, "manifest", "get", "--format", "raw-body", f"{repo}@{digest}"],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except OSError as e:
        raise OracleError(f"regctl: {e}") from e
    if r.returncode != 0:
        raise OracleError(f"regctl manifest get {repo}@{digest}: {r.stderr.strip()}")
    try:
        manifest = json.loads(r.stdout)
    except json.JSONDecodeError as e:
        raise OracleError(f"regctl: unreadable manifest for {repo}@{digest}") from e
    if manifest.get("mediaType") not in INDEX_TYPES and "manifests" not in manifest:
        return []
    children = [m.get("digest", "") for m in manifest.get("manifests", [])]
    if not all(DIGEST.match(c) for c in children):
        raise OracleError(f"{repo}@{digest}: index lists a malformed digest")
    return children


def step_seconds(step: str) -> int:
    m = re.fullmatch(r"(\d+)([smh])", step)
    if not m:
        raise OracleError(f"ORACLE_STEP={step!r}: expected a number and s, m or h")
    return int(m.group(1)) * STEP_UNITS[m.group(2)]


class Prometheus:
    def __init__(self, url: str, token: str | None) -> None:
        if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
            raise OracleError(f"PROMETHEUS_URL={url!r}: expected an http or https URL")
        self.url = url.rstrip("/") + "/api/v1/query"
        self.headers = {"Accept": "application/json"}
        if token:
            self.headers["Authorization"] = f"Bearer {token}"

    def query(self, promql: str, at: datetime) -> list[dict]:
        data = urllib.parse.urlencode({"query": promql, "time": f"{at.timestamp():.3f}"})
        # The scheme is checked in __init__: http or https only.
        request = urllib.request.Request(self.url, data=data.encode(), headers=self.headers)  # noqa: S310
        try:
            with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310
                body = json.load(response)
        except (OSError, ValueError) as e:
            raise OracleError(f"prometheus: {e}") from e
        if body.get("status") != "success":
            raise OracleError(f"prometheus: {body.get('errorType')}: {body.get('error')}")
        return body["data"]["result"]


def selector(matchers: list[str]) -> str:
    return "kube_pod_container_info{" + ",".join(m for m in matchers if m) + "}"


def answer(query: dict, env: dict[str, str], now: datetime) -> dict:
    digest = query.get("digest", "")
    if not DIGEST.match(digest):
        raise OracleError(f"digest {digest!r} is not a sha256 digest")
    url = env.get("PROMETHEUS_URL")
    if not url:
        raise OracleError("PROMETHEUS_URL is not set")
    since = datetime.fromisoformat(query["since"])
    if since.tzinfo is None:
        since = since.replace(tzinfo=UTC)
    window = int((now - since).total_seconds())
    if window <= 0:
        raise OracleError(f"since {since.isoformat()} is not in the past")
    step = env.get("ORACLE_STEP", "5m")
    precision = step_seconds(step)
    extra = env.get("ORACLE_MATCHERS", "").strip()
    prom = Prometheus(url, env.get("PROMETHEUS_BEARER_TOKEN"))

    # 1. Coverage: the window must hold kube-state-metrics data from its start, or "unseen" lies.
    coverage = prom.query(
        f"min(min_over_time(timestamp(count({selector([extra])}))[{window}s:{step}]))", now
    )
    if not coverage:
        raise OracleError(
            f"no kube_pod_container_info{{{extra}}} since {since.isoformat()}: "
            "is kube-state-metrics scraped?"
        )
    first = datetime.fromtimestamp(float(coverage[0]["value"][1]), UTC)
    if (first - since).total_seconds() > 2 * precision:
        raise OracleError(
            f"history starts at {first.isoformat()}, after since {since.isoformat()}: "
            "retention shorter than the idle window"
        )

    # 2. Sighting: the index digest or any of its platform manifests.
    digests = [
        digest,
        *platform_digests(
            repository(query["image_ref"]), digest, env.get("ORACLE_REGCTL", "regctl")
        ),
    ]
    image_id = 'image_id=~".*@(' + "|".join(digests) + ')"'
    found = prom.query(
        "max by (namespace) (max_over_time(timestamp("
        f"{selector([image_id, extra])})[{window}s:{step}]))",
        now,
    )
    if not found:
        return {
            "last_seen": None,
            "detail": f"no pod ran {digest[:19]} since {since.isoformat()} "
            f"({len(digests)} digests checked)",
        }
    latest = max(found, key=lambda r: float(r["value"][1]))
    seen = datetime.fromtimestamp(float(latest["value"][1]), UTC)
    namespaces = sorted(r["metric"].get("namespace", "?") for r in found)
    return {
        "last_seen": seen.isoformat().replace("+00:00", "Z"),
        "detail": f"kube_pod_container_info in {', '.join(namespaces)} (precision {step})",
    }


def main() -> int:
    try:
        query = json.load(sys.stdin)
        print(json.dumps(answer(query, dict(os.environ), datetime.now(UTC))))
    except (OracleError, KeyError, ValueError) as e:
        print(f"prometheus oracle: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
