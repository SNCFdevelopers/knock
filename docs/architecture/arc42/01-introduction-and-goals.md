# Introduction and Goals

## What knock is (and isn't)

knock is a **stamper** and **single front door** for external container images — *not* an
image mirror. A mirror (`skopeo sync`, Harbor replication) makes a byte-for-byte copy. knock does
more: it routes every external image through one declarative policy, optionally **rebuilds** it
through a hardening transform (internal CAs, internal package mirrors), and **stamps** it with
standardized, portable provenance — plus, on **every placed image** (copy and rebuild), a
package-level **SBOM** (SPDX and/or CycloneDX) that standalone `syft` generates and attaches as an
OCI referrer.

The value lands at incident time. When a critical CVE drops, the stamp (lineage, ownership) and the
SBOM (package inventory) turn *"which images ship the vulnerable package, and who owns them?"* into a
single query in the tools you already run. knock produces both facts; it never runs the query. Two
consequences drive the design:

- **The label is the product.** knock's value flows through the stamp *and the SBOM* into someone
  else's query tool, so the provenance surface (annotation schema + SPDX) is the public API:
  standardized, portable, trustworthy.
- **Coverage gates value.** A stamp on part of the fleet yields a blast-radius query with blind
  spots. knock's worth is proportional to it being the *mandatory* path for external images.

See the [roadmap](../../roadmap.md) for the product thesis in full.
