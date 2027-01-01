# Configure Harbor for knock

knock lands every image **by digest first**, without a tag, and writes the tag last, once the
image carries its stamp, SBOM, attestations and, when admitted, its signature. A plain copy lands
with `regctl image copy`, a rebuild with a BuildKit push by digest. Until the tag is written,
the destination repository holds an **untagged** artifact for a few seconds to a few minutes
(longer when a probe runs on several platforms, or when syft scans a large image: up to 10 minutes
per platform).

Harbor accepts a manifest pushed by digest and records it as an artifact with no tag. Two
Harbor features delete untagged artifacts, and neither waits:

| Feature | What it deletes | Grace period |
|---|---|---|
| Garbage collection with *Allow garbage collection on untagged artifacts* (`delete_untagged`) | every artifact with no tag | none: the 2-hour `time_window` applies to blobs only |
| Tag retention, with untagged artifacts included (the default of a rule) | every artifact no rule retains | what the rules say |

If one of them runs inside that window, the next step finds no manifest and fails. The operation
is reported as failed, the destination tag stays where it was, and the next `reconcile` lands
the image again. It never places an incomplete image, but the run fails for nothing.

## Recommended settings

1. **Garbage collection: do not delete untagged artifacts.** Untick *Allow garbage
   collection on untagged artifacts* (Administration, Clean Up). Through the API:

   ```bash
   curl -s -u "$HARBOR_USER:$HARBOR_PASSWORD" \
     https://harbor.example.com/api/v2.0/system/gc/schedule | jq '.job_parameters'
   # "{\"delete_untagged\":false, ...}"
   ```

   GC then only frees blobs that nothing references, after its own 2-hour window.

2. **Retention: let untagged artifacts age before they go.** In each project knock writes
   to, add a rule *retain the artifacts pushed within the last 1 day*, on repositories `**`
   and tags `**`, with *untagged artifacts* included. A rule retains, it never deletes, so
   this one only protects recent pushes; your other rules are unchanged. Untagged artifacts
   older than a day (the previous digest of a tag knock moved, a landing that failed)
   are removed by retention, and GC frees their blobs afterwards.

   The rule as Harbor stores it:

   ```json
   {
     "action": "retain",
     "template": "nDaysSinceLastPush",
     "params": {"nDaysSinceLastPush": 1},
     "tag_selectors": [
       {"kind": "doublestar", "decoration": "matches", "pattern": "**",
        "extras": "{\"untagged\":true}"}
     ],
     "scope_selectors": {
       "repository": [{"kind": "doublestar", "decoration": "repoMatches", "pattern": "**"}]
     }
   }
   ```

With both settings, nothing deletes an artifact pushed less than a day ago, so a landing
always finds its manifest when knock writes the tag.

## Referrers

Retention and GC delete an artifact's OCI referrers with it (knock's signature, SBOM and
attestations). Keep that in mind when a retention rule targets tags knock placed: see
[the deletion & retention model](../explanation/deletion-and-retention.md).
