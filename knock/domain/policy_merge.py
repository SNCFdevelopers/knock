"""Resolve `defaults` into each `import` (spec §3.4, rule B).

Maps (`tags`, `archive`) shallow-merge key-by-key, one level; lists (`transform`,
`remediate`, `destinations`, `platforms`) replace wholesale. `template` annotations live on the
spec rather than in `defaults`, and merge key by key too; `declarations` likewise, field by field
within each analyzer. Merge is decided on *field presence
in the raw input*, so a field the import omitted is taken from defaults — Pydantic
default values do not count as "present".
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from knock.domain.mirror_policy import (
    Archive,
    Declarations,
    Destination,
    Probe,
    Spec,
    TagSelection,
    Template,
    TransformStep,
    Variant,
)


@dataclass(frozen=True)
class ResolvedImport:
    name: str
    tags: TagSelection
    destinations: list[Destination] | None
    transform: list[TransformStep]
    remediate: list[TransformStep]
    archive: Archive | None
    platforms: list[str] | None
    variants: list[Variant] | None
    owners: list[str] | None
    vendor: str | None
    annotations: dict[str, str]  # from `template`, merged
    probe: Probe | None = None
    # from `declarations`, merged: analyzer -> field -> value
    declarations: dict[str, dict[str, str]] = dataclasses.field(default_factory=dict)


def _merge_tags(default: TagSelection, override: TagSelection) -> TagSelection:
    # shallow-merge: a field the override set explicitly wins; otherwise inherit.
    # `model_fields_set` tells us which fields were explicitly provided.
    merged = default.model_dump(by_alias=False)
    for field in override.model_fields_set:
        merged[field] = getattr(override, field)
    return TagSelection.model_validate(merged)


def _merge_archive(default: Archive, override: Archive) -> Archive:
    # shallow-merge: a field the override set explicitly wins; otherwise inherit.
    merged = default.model_dump(by_alias=False)
    for field in override.model_fields_set:
        merged[field] = getattr(override, field)
    return Archive.model_validate(merged)


def _annotations(template: Template | None) -> dict[str, str]:
    return template.metadata.annotations if template is not None else {}


def merge_declarations(
    policy: Declarations | None, imp: Declarations | None
) -> dict[str, dict[str, str]]:
    """The import's declarations over the policy's, field by field within each analyzer."""
    merged: dict[str, dict[str, str]] = {}
    for declared in (policy, imp):
        if declared is None:
            continue
        for analyzer, fields in declared.analyzers.items():
            merged[analyzer] = merged.get(analyzer, {}) | fields
    return merged


def resolve_imports(spec: Spec) -> list[ResolvedImport]:
    d = spec.defaults
    resolved: list[ResolvedImport] = []
    for imp in spec.imports:
        tags = imp.tags if d is None or d.tags is None else _merge_tags(d.tags, imp.tags)
        destinations = (
            imp.destinations if imp.destinations is not None else (d.destinations if d else None)
        )
        transform = (
            imp.transform if imp.transform is not None else ((d.transform if d else None) or [])
        )
        remediate = (
            imp.remediate if imp.remediate is not None else ((d.remediate if d else None) or [])
        )
        archive: Archive | None
        if imp.archive is not None:
            archive = (
                _merge_archive(d.archive, imp.archive)
                if d is not None and d.archive is not None
                else imp.archive
            )
        else:
            archive = d.archive if d is not None else None
        platforms = imp.platforms if imp.platforms is not None else (d.platforms if d else None)
        owners = imp.owners if imp.owners is not None else (d.owners if d else None)
        vendor = imp.vendor if imp.vendor is not None else (d.vendor if d else None)
        probe = imp.probe if imp.probe is not None else (d.probe if d else None)
        resolved.append(
            ResolvedImport(
                name=imp.name,
                tags=tags,
                destinations=destinations,
                transform=transform,
                remediate=remediate,
                archive=archive,
                platforms=platforms,
                variants=imp.variants,
                owners=owners,
                vendor=vendor,
                probe=probe,
                annotations=_annotations(spec.template) | _annotations(imp.template),
                declarations=merge_declarations(spec.declarations, imp.declarations),
            )
        )
    return resolved
