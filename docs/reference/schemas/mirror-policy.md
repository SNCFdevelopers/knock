# MirrorPolicy

- [1. Property `apiVersion`](#apiVersion)
- [2. Property `kind`](#kind)
- [3. Property `metadata`](#metadata)
  - [3.1. Property `name`](#metadata_name)
  - [3.2. Property `labels`](#metadata_labels)
    - [3.2.1. Property `additionalProperties`](#metadata_labels_additionalProperties)
- [4. Property `spec`](#spec)
  - [4.1. Property `artifactType`](#spec_artifactType)
  - [4.2. Property `source`](#spec_source)
    - [4.2.1. Property `RegistrySource`](#spec_source_anyOf_i0)
      - [4.2.1.1. Property `registry`](#spec_source_anyOf_i0_registry)
      - [4.2.1.2. Property `repository`](#spec_source_anyOf_i0_repository)
    - [4.2.2. Property `GitSource`](#spec_source_anyOf_i1)
      - [4.2.2.1. Property `url`](#spec_source_anyOf_i1_url)
      - [4.2.2.2. Property `ref`](#spec_source_anyOf_i1_ref)
      - [4.2.2.3. Property `path`](#spec_source_anyOf_i1_path)
        - [4.2.2.3.1. Property `item 0`](#spec_source_anyOf_i1_path_anyOf_i0)
        - [4.2.2.3.2. Property `item 1`](#spec_source_anyOf_i1_path_anyOf_i1)
  - [4.3. Property `deletionMode`](#spec_deletionMode)
    - [4.3.1. Property `DeletionMode`](#spec_deletionMode_anyOf_i0)
    - [4.3.2. Property `item 1`](#spec_deletionMode_anyOf_i1)
  - [4.4. Property `admit`](#spec_admit)
  - [4.5. Property `defaults`](#spec_defaults)
    - [4.5.1. Property `Defaults`](#spec_defaults_anyOf_i0)
      - [4.5.1.1. Property `destinations`](#spec_defaults_anyOf_i0_destinations)
        - [4.5.1.1.1. Property `item 0`](#spec_defaults_anyOf_i0_destinations_anyOf_i0)
          - [4.5.1.1.1.1. Destination](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items)
            - [4.5.1.1.1.1.1. Property `registry`](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items_registry)
              - [4.5.1.1.1.1.1.1. Property `item 0`](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items_registry_anyOf_i0)
              - [4.5.1.1.1.1.1.2. Property `item 1`](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items_registry_anyOf_i1)
            - [4.5.1.1.1.1.2. Property `project`](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items_project)
            - [4.5.1.1.1.1.3. Property `repository`](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items_repository)
        - [4.5.1.1.2. Property `item 1`](#spec_defaults_anyOf_i0_destinations_anyOf_i1)
      - [4.5.1.2. Property `transform`](#spec_defaults_anyOf_i0_transform)
        - [4.5.1.2.1. Property `item 0`](#spec_defaults_anyOf_i0_transform_anyOf_i0)
          - [4.5.1.2.1.1. TransformStep](#spec_defaults_anyOf_i0_transform_anyOf_i0_items)
            - [4.5.1.2.1.1.1. Property `item 0`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0)
              - [4.5.1.2.1.1.1.1. Property `injectCA`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0_injectCA)
                - [4.5.1.2.1.1.1.1.1. Property `certs`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0_injectCA_certs)
                  - [4.5.1.2.1.1.1.1.1.1. certs items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0_injectCA_certs_items)
            - [4.5.1.2.1.1.2. Property `item 1`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i1)
              - [4.5.1.2.1.1.2.1. Property `rewritePackageSources`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i1_rewritePackageSources)
                - [4.5.1.2.1.1.2.1.1. Property `mirror`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i1_rewritePackageSources_mirror)
            - [4.5.1.2.1.1.3. Property `item 2`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i2)
              - [4.5.1.2.1.1.3.1. Property `setTimezone`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i2_setTimezone)
                - [4.5.1.2.1.1.3.1.1. Property `zone`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i2_setTimezone_zone)
            - [4.5.1.2.1.1.4. Property `item 3`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i3)
              - [4.5.1.2.1.1.4.1. Property `upgradePackages`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i3_upgradePackages)
            - [4.5.1.2.1.1.5. Property `item 4`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i4)
              - [4.5.1.2.1.1.5.1. Property `dropSetuid`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i4_dropSetuid)
            - [4.5.1.2.1.1.6. Property `item 5`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5)
              - [4.5.1.2.1.1.6.1. Property `setHealthcheck`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck)
                - [4.5.1.2.1.1.6.1.1. Property `command`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_command)
                  - [4.5.1.2.1.1.6.1.1.1. command items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_command_items)
                - [4.5.1.2.1.1.6.1.2. Property `interval`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_interval)
                  - [4.5.1.2.1.1.6.1.2.1. Property `item 0`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_interval_anyOf_i0)
                  - [4.5.1.2.1.1.6.1.2.2. Property `item 1`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_interval_anyOf_i1)
                - [4.5.1.2.1.1.6.1.3. Property `timeout`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_timeout)
                  - [4.5.1.2.1.1.6.1.3.1. Property `item 0`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_timeout_anyOf_i0)
                  - [4.5.1.2.1.1.6.1.3.2. Property `item 1`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_timeout_anyOf_i1)
                - [4.5.1.2.1.1.6.1.4. Property `retries`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_retries)
                  - [4.5.1.2.1.1.6.1.4.1. Property `item 0`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_retries_anyOf_i0)
                  - [4.5.1.2.1.1.6.1.4.2. Property `item 1`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_retries_anyOf_i1)
            - [4.5.1.2.1.1.7. Property `item 6`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6)
              - [4.5.1.2.1.1.7.1. Property `setLabels`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6_setLabels)
                - [4.5.1.2.1.1.7.1.1. Property `labels`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6_setLabels_labels)
                  - [4.5.1.2.1.1.7.1.1.1. Property `additionalProperties`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6_setLabels_labels_additionalProperties)
            - [4.5.1.2.1.1.8. Property `item 7`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i7)
              - [4.5.1.2.1.1.8.1. Property `setUser`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i7_setUser)
                - [4.5.1.2.1.1.8.1.1. Property `user`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i7_setUser_user)
            - [4.5.1.2.1.1.9. Property `item 8`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8)
              - [4.5.1.2.1.1.9.1. Property `removePackages`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8_removePackages)
                - [4.5.1.2.1.1.9.1.1. Property `packages`](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8_removePackages_packages)
                  - [4.5.1.2.1.1.9.1.1.1. packages items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8_removePackages_packages_items)
        - [4.5.1.2.2. Property `item 1`](#spec_defaults_anyOf_i0_transform_anyOf_i1)
      - [4.5.1.3. Property `remediate`](#spec_defaults_anyOf_i0_remediate)
        - [4.5.1.3.1. Property `item 0`](#spec_defaults_anyOf_i0_remediate_anyOf_i0)
          - [4.5.1.3.1.1. TransformStep](#spec_defaults_anyOf_i0_remediate_anyOf_i0_items)
        - [4.5.1.3.2. Property `item 1`](#spec_defaults_anyOf_i0_remediate_anyOf_i1)
      - [4.5.1.4. Property `archive`](#spec_defaults_anyOf_i0_archive)
        - [4.5.1.4.1. Property `Archive`](#spec_defaults_anyOf_i0_archive_anyOf_i0)
          - [4.5.1.4.1.1. Property `keep`](#spec_defaults_anyOf_i0_archive_anyOf_i0_keep)
            - [4.5.1.4.1.1.1. Property `item 0`](#spec_defaults_anyOf_i0_archive_anyOf_i0_keep_anyOf_i0)
            - [4.5.1.4.1.1.2. Property `item 1`](#spec_defaults_anyOf_i0_archive_anyOf_i0_keep_anyOf_i1)
          - [4.5.1.4.1.2. Property `olderThanDays`](#spec_defaults_anyOf_i0_archive_anyOf_i0_olderThanDays)
            - [4.5.1.4.1.2.1. Property `item 0`](#spec_defaults_anyOf_i0_archive_anyOf_i0_olderThanDays_anyOf_i0)
            - [4.5.1.4.1.2.2. Property `item 1`](#spec_defaults_anyOf_i0_archive_anyOf_i0_olderThanDays_anyOf_i1)
        - [4.5.1.4.2. Property `item 1`](#spec_defaults_anyOf_i0_archive_anyOf_i1)
      - [4.5.1.5. Property `tags`](#spec_defaults_anyOf_i0_tags)
        - [4.5.1.5.1. Property `TagSelection`](#spec_defaults_anyOf_i0_tags_anyOf_i0)
          - [4.5.1.5.1.1. Property `includeRegex`](#spec_defaults_anyOf_i0_tags_anyOf_i0_includeRegex)
            - [4.5.1.5.1.1.1. Property `item 0`](#spec_defaults_anyOf_i0_tags_anyOf_i0_includeRegex_anyOf_i0)
            - [4.5.1.5.1.1.2. Property `item 1`](#spec_defaults_anyOf_i0_tags_anyOf_i0_includeRegex_anyOf_i1)
          - [4.5.1.5.1.2. Property `excludeRegex`](#spec_defaults_anyOf_i0_tags_anyOf_i0_excludeRegex)
            - [4.5.1.5.1.2.1. excludeRegex items](#spec_defaults_anyOf_i0_tags_anyOf_i0_excludeRegex_items)
          - [4.5.1.5.1.3. Property `semverOnly`](#spec_defaults_anyOf_i0_tags_anyOf_i0_semverOnly)
          - [4.5.1.5.1.4. Property `names`](#spec_defaults_anyOf_i0_tags_anyOf_i0_names)
            - [4.5.1.5.1.4.1. names items](#spec_defaults_anyOf_i0_tags_anyOf_i0_names_items)
          - [4.5.1.5.1.5. Property `aliases`](#spec_defaults_anyOf_i0_tags_anyOf_i0_aliases)
            - [4.5.1.5.1.5.1. aliases items](#spec_defaults_anyOf_i0_tags_anyOf_i0_aliases_items)
          - [4.5.1.5.1.6. Property `pins`](#spec_defaults_anyOf_i0_tags_anyOf_i0_pins)
            - [4.5.1.5.1.6.1. Property `additionalProperties`](#spec_defaults_anyOf_i0_tags_anyOf_i0_pins_additionalProperties)
        - [4.5.1.5.2. Property `item 1`](#spec_defaults_anyOf_i0_tags_anyOf_i1)
      - [4.5.1.6. Property `platforms`](#spec_defaults_anyOf_i0_platforms)
        - [4.5.1.6.1. Property `item 0`](#spec_defaults_anyOf_i0_platforms_anyOf_i0)
          - [4.5.1.6.1.1. item 0 items](#spec_defaults_anyOf_i0_platforms_anyOf_i0_items)
        - [4.5.1.6.2. Property `item 1`](#spec_defaults_anyOf_i0_platforms_anyOf_i1)
      - [4.5.1.7. Property `owners`](#spec_defaults_anyOf_i0_owners)
        - [4.5.1.7.1. Property `item 0`](#spec_defaults_anyOf_i0_owners_anyOf_i0)
          - [4.5.1.7.1.1. item 0 items](#spec_defaults_anyOf_i0_owners_anyOf_i0_items)
        - [4.5.1.7.2. Property `item 1`](#spec_defaults_anyOf_i0_owners_anyOf_i1)
      - [4.5.1.8. Property `vendor`](#spec_defaults_anyOf_i0_vendor)
        - [4.5.1.8.1. Property `item 0`](#spec_defaults_anyOf_i0_vendor_anyOf_i0)
        - [4.5.1.8.2. Property `item 1`](#spec_defaults_anyOf_i0_vendor_anyOf_i1)
      - [4.5.1.9. Property `probe`](#spec_defaults_anyOf_i0_probe)
        - [4.5.1.9.1. Property `Probe`](#spec_defaults_anyOf_i0_probe_anyOf_i0)
          - [4.5.1.9.1.1. Property `command`](#spec_defaults_anyOf_i0_probe_anyOf_i0_command)
            - [4.5.1.9.1.1.1. command items](#spec_defaults_anyOf_i0_probe_anyOf_i0_command_items)
        - [4.5.1.9.2. Property `item 1`](#spec_defaults_anyOf_i0_probe_anyOf_i1)
    - [4.5.2. Property `item 1`](#spec_defaults_anyOf_i1)
  - [4.6. Property `template`](#spec_template)
    - [4.6.1. Property `Template`](#spec_template_anyOf_i0)
      - [4.6.1.1. Property `metadata`](#spec_template_anyOf_i0_metadata)
        - [4.6.1.1.1. Property `annotations`](#spec_template_anyOf_i0_metadata_annotations)
          - [4.6.1.1.1.1. Property `org.opencontainers.image.source`](#spec_template_anyOf_i0_metadata_annotations_orgopencontainersimagesource)
          - [4.6.1.1.1.2. Property `additionalProperties`](#spec_template_anyOf_i0_metadata_annotations_additionalProperties)
            - [4.6.1.1.1.2.1. Must **not** be](#autogenerated_heading_2)
    - [4.6.2. Property `item 1`](#spec_template_anyOf_i1)
  - [4.7. Property `declarations`](#spec_declarations)
    - [4.7.1. Property `Declarations`](#spec_declarations_anyOf_i0)
      - [4.7.1.1. Property `analyzers`](#spec_declarations_anyOf_i0_analyzers)
        - [4.7.1.1.1. Pattern Property `^[a-z0-9]+([_-][a-z0-9]+)*$`](#spec_declarations_anyOf_i0_analyzers_pattern1)
          - [4.7.1.1.1.1. Pattern Property `^[a-z0-9]+([_-][a-z0-9]+)*$`](#spec_declarations_anyOf_i0_analyzers_pattern1_pattern1)
            - [4.7.1.1.1.1.1. Must **not** be](#autogenerated_heading_3)
    - [4.7.2. Property `item 1`](#spec_declarations_anyOf_i1)
  - [4.8. Property `imports`](#spec_imports)
    - [4.8.1. ImportProfile](#spec_imports_items)
      - [4.8.1.1. Property `name`](#spec_imports_items_name)
      - [4.8.1.2. Property `tags`](#spec_imports_items_tags)
      - [4.8.1.3. Property `destinations`](#spec_imports_items_destinations)
        - [4.8.1.3.1. Property `item 0`](#spec_imports_items_destinations_anyOf_i0)
          - [4.8.1.3.1.1. Destination](#spec_imports_items_destinations_anyOf_i0_items)
        - [4.8.1.3.2. Property `item 1`](#spec_imports_items_destinations_anyOf_i1)
      - [4.8.1.4. Property `transform`](#spec_imports_items_transform)
        - [4.8.1.4.1. Property `item 0`](#spec_imports_items_transform_anyOf_i0)
          - [4.8.1.4.1.1. TransformStep](#spec_imports_items_transform_anyOf_i0_items)
        - [4.8.1.4.2. Property `item 1`](#spec_imports_items_transform_anyOf_i1)
      - [4.8.1.5. Property `remediate`](#spec_imports_items_remediate)
        - [4.8.1.5.1. Property `item 0`](#spec_imports_items_remediate_anyOf_i0)
          - [4.8.1.5.1.1. TransformStep](#spec_imports_items_remediate_anyOf_i0_items)
        - [4.8.1.5.2. Property `item 1`](#spec_imports_items_remediate_anyOf_i1)
      - [4.8.1.6. Property `archive`](#spec_imports_items_archive)
        - [4.8.1.6.1. Property `Archive`](#spec_imports_items_archive_anyOf_i0)
        - [4.8.1.6.2. Property `item 1`](#spec_imports_items_archive_anyOf_i1)
      - [4.8.1.7. Property `platforms`](#spec_imports_items_platforms)
        - [4.8.1.7.1. Property `item 0`](#spec_imports_items_platforms_anyOf_i0)
          - [4.8.1.7.1.1. item 0 items](#spec_imports_items_platforms_anyOf_i0_items)
        - [4.8.1.7.2. Property `item 1`](#spec_imports_items_platforms_anyOf_i1)
      - [4.8.1.8. Property `variants`](#spec_imports_items_variants)
        - [4.8.1.8.1. Property `item 0`](#spec_imports_items_variants_anyOf_i0)
          - [4.8.1.8.1.1. Variant](#spec_imports_items_variants_anyOf_i0_items)
            - [4.8.1.8.1.1.1. Property `name`](#spec_imports_items_variants_anyOf_i0_items_name)
            - [4.8.1.8.1.1.2. Property `suffix`](#spec_imports_items_variants_anyOf_i0_items_suffix)
            - [4.8.1.8.1.1.3. Property `transform`](#spec_imports_items_variants_anyOf_i0_items_transform)
              - [4.8.1.8.1.1.3.1. Property `item 0`](#spec_imports_items_variants_anyOf_i0_items_transform_anyOf_i0)
                - [4.8.1.8.1.1.3.1.1. TransformStep](#spec_imports_items_variants_anyOf_i0_items_transform_anyOf_i0_items)
              - [4.8.1.8.1.1.3.2. Property `item 1`](#spec_imports_items_variants_anyOf_i0_items_transform_anyOf_i1)
            - [4.8.1.8.1.1.4. Property `remediate`](#spec_imports_items_variants_anyOf_i0_items_remediate)
              - [4.8.1.8.1.1.4.1. Property `item 0`](#spec_imports_items_variants_anyOf_i0_items_remediate_anyOf_i0)
                - [4.8.1.8.1.1.4.1.1. TransformStep](#spec_imports_items_variants_anyOf_i0_items_remediate_anyOf_i0_items)
              - [4.8.1.8.1.1.4.2. Property `item 1`](#spec_imports_items_variants_anyOf_i0_items_remediate_anyOf_i1)
        - [4.8.1.8.2. Property `item 1`](#spec_imports_items_variants_anyOf_i1)
      - [4.8.1.9. Property `owners`](#spec_imports_items_owners)
        - [4.8.1.9.1. Property `item 0`](#spec_imports_items_owners_anyOf_i0)
          - [4.8.1.9.1.1. item 0 items](#spec_imports_items_owners_anyOf_i0_items)
        - [4.8.1.9.2. Property `item 1`](#spec_imports_items_owners_anyOf_i1)
      - [4.8.1.10. Property `vendor`](#spec_imports_items_vendor)
        - [4.8.1.10.1. Property `item 0`](#spec_imports_items_vendor_anyOf_i0)
        - [4.8.1.10.2. Property `item 1`](#spec_imports_items_vendor_anyOf_i1)
      - [4.8.1.11. Property `probe`](#spec_imports_items_probe)
        - [4.8.1.11.1. Property `Probe`](#spec_imports_items_probe_anyOf_i0)
        - [4.8.1.11.2. Property `item 1`](#spec_imports_items_probe_anyOf_i1)
      - [4.8.1.12. Property `template`](#spec_imports_items_template)
        - [4.8.1.12.1. Property `Template`](#spec_imports_items_template_anyOf_i0)
        - [4.8.1.12.2. Property `item 1`](#spec_imports_items_template_anyOf_i1)
      - [4.8.1.13. Property `declarations`](#spec_imports_items_declarations)
        - [4.8.1.13.1. Property `Declarations`](#spec_imports_items_declarations_anyOf_i0)
        - [4.8.1.13.2. Property `item 1`](#spec_imports_items_declarations_anyOf_i1)

**Title:** MirrorPolicy

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                     | Pattern | Type   | Deprecated | Definition          | Title/Description |
| ---------------------------- | ------- | ------ | ---------- | ------------------- | ----------------- |
| + [apiVersion](#apiVersion ) | No      | const  | No         | -                   | Apiversion        |
| + [kind](#kind )             | No      | const  | No         | -                   | Kind              |
| + [metadata](#metadata )     | No      | object | No         | In #/$defs/Metadata | Metadata          |
| + [spec](#spec )             | No      | object | No         | In #/$defs/Spec     | Spec              |

## <a name="apiVersion"></a>1. Property `apiVersion`

**Title:** Apiversion

|              |         |
| ------------ | ------- |
| **Type**     | `const` |
| **Required** | Yes     |

**Description:** API version; pinned to `knock.io/v1alpha1`.

Specific value: `"knock.io/v1alpha1"`

## <a name="kind"></a>2. Property `kind`

**Title:** Kind

|              |         |
| ------------ | ------- |
| **Type**     | `const` |
| **Required** | Yes     |

**Description:** Resource kind; always `MirrorPolicy`.

Specific value: `"MirrorPolicy"`

## <a name="metadata"></a>3. Property `metadata`

**Title:** Metadata

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | Yes              |
| **Additional properties** | Not allowed      |
| **Defined in**            | #/$defs/Metadata |

**Description:** Policy metadata (name, labels).

| Property                      | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [name](#metadata_name )     | No      | string | No         | -          | Name              |
| - [labels](#metadata_labels ) | No      | object | No         | -          | Labels            |

### <a name="metadata_name"></a>3.1. Property `name`

**Title:** Name

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Policy name; stamped as `io.knock.policy` and used for collision checks.

### <a name="metadata_labels"></a>3.2. Property `labels`

**Title:** Labels

|                           |                                                                                              |
| ------------------------- | -------------------------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                                     |
| **Required**              | No                                                                                           |
| **Additional properties** | [Each additional property must conform to the schema](#metadata_labels_additionalProperties) |

**Description:** Free-form labels (not stamped).

| Property                                     | Pattern | Type   | Deprecated | Definition | Title/Description |
| -------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#metadata_labels_additionalProperties ) | No      | string | No         | -          | -                 |

#### <a name="metadata_labels_additionalProperties"></a>3.2.1. Property `additionalProperties`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

## <a name="spec"></a>4. Property `spec`

**Title:** Spec

|                           |              |
| ------------------------- | ------------ |
| **Type**                  | `object`     |
| **Required**              | Yes          |
| **Additional properties** | Not allowed  |
| **Defined in**            | #/$defs/Spec |

**Description:** Policy specification.

| Property                              | Pattern | Type             | Deprecated | Definition              | Title/Description                                                                                                                                                                                                                                                                                               |
| ------------------------------------- | ------- | ---------------- | ---------- | ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [artifactType](#spec_artifactType ) | No      | enum (of string) | No         | In #/$defs/ArtifactType | ArtifactType                                                                                                                                                                                                                                                                                                    |
| + [source](#spec_source )             | No      | Combination      | No         | -                       | Source                                                                                                                                                                                                                                                                                                          |
| - [deletionMode](#spec_deletionMode ) | No      | Combination      | No         | -                       | Policy-level deletion mode; \`null\` ⇒ defer to the destination/global cascade.                                                                                                                                                                                                                                 |
| - [admit](#spec_admit )               | No      | boolean          | No         | -                       | Admit                                                                                                                                                                                                                                                                                                           |
| - [defaults](#spec_defaults )         | No      | Combination      | No         | -                       | Defaults inherited by every import.                                                                                                                                                                                                                                                                             |
| - [template](#spec_template )         | No      | Combination      | No         | -                       | Template for every import. As in a Kubernetes Deployment, describes what the policy creates. Changing it alone places nothing again: an artifact already placed keeps its annotations until its next placement.                                                                                                 |
| - [declarations](#spec_declarations ) | No      | Combination      | No         | -                       | What the operator declares about every image the policy places, for regis to read. knock signs them in a \`https://regis.dev/predicate/declarations/v1\` attestation on every image it places, and attests again an image already placed when they change. Requires a configured signer, and a registry source. |
| + [imports](#spec_imports )           | No      | array            | No         | -                       | Imports                                                                                                                                                                                                                                                                                                         |

### <a name="spec_artifactType"></a>4.1. Property `artifactType`

**Title:** ArtifactType

|                |                      |
| -------------- | -------------------- |
| **Type**       | `enum (of string)`   |
| **Required**   | Yes                  |
| **Defined in** | #/$defs/ArtifactType |

**Description:** Artifact kind: `image` | `helmChart` | `generic` | `skill`.

Must be one of:
* "image"
* "helmChart"
* "generic"
* "skill"

### <a name="spec_source"></a>4.2. Property `source`

**Title:** Source

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | Yes              |
| **Additional properties** | Any type allowed |

**Description:** Upstream source: a registry, or a git repository.

| Any of(Option)                          |
| --------------------------------------- |
| [RegistrySource](#spec_source_anyOf_i0) |
| [GitSource](#spec_source_anyOf_i1)      |

#### <a name="spec_source_anyOf_i0"></a>4.2.1. Property `RegistrySource`

**Title:** RegistrySource

|                           |                        |
| ------------------------- | ---------------------- |
| **Type**                  | `object`               |
| **Required**              | No                     |
| **Additional properties** | Not allowed            |
| **Defined in**            | #/$defs/RegistrySource |

| Property                                          | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [registry](#spec_source_anyOf_i0_registry )     | No      | string | No         | -          | Registry          |
| + [repository](#spec_source_anyOf_i0_repository ) | No      | string | No         | -          | Repository        |

##### <a name="spec_source_anyOf_i0_registry"></a>4.2.1.1. Property `registry`

**Title:** Registry

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Source registry host, e.g. `docker.io`.

##### <a name="spec_source_anyOf_i0_repository"></a>4.2.1.2. Property `repository`

**Title:** Repository

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Source repository, e.g. `library/redis`.

#### <a name="spec_source_anyOf_i1"></a>4.2.2. Property `GitSource`

**Title:** GitSource

|                           |                   |
| ------------------------- | ----------------- |
| **Type**                  | `object`          |
| **Required**              | No                |
| **Additional properties** | Not allowed       |
| **Defined in**            | #/$defs/GitSource |

| Property                              | Pattern | Type        | Deprecated | Definition | Title/Description |
| ------------------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| + [url](#spec_source_anyOf_i1_url )   | No      | string      | No         | -          | Url               |
| - [ref](#spec_source_anyOf_i1_ref )   | No      | string      | No         | -          | Ref               |
| - [path](#spec_source_anyOf_i1_path ) | No      | Combination | No         | -          | Path              |

##### <a name="spec_source_anyOf_i1_url"></a>4.2.2.1. Property `url`

**Title:** Url

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Upstream git repository URL, e.g. `https://github.com/o/r.git`.

##### <a name="spec_source_anyOf_i1_ref"></a>4.2.2.2. Property `ref`

**Title:** Ref

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |
| **Default**  | `"HEAD"` |

**Description:** Branch, tag, or commit to ingest. Resolved to an immutable commit sha.

##### <a name="spec_source_anyOf_i1_path"></a>4.2.2.3. Property `path`

**Title:** Path

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Sub-directory holding the artifact; the repository root when omitted.

| Any of(Option)                                |
| --------------------------------------------- |
| [item 0](#spec_source_anyOf_i1_path_anyOf_i0) |
| [item 1](#spec_source_anyOf_i1_path_anyOf_i1) |

###### <a name="spec_source_anyOf_i1_path_anyOf_i0"></a>4.2.2.3.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_source_anyOf_i1_path_anyOf_i1"></a>4.2.2.3.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

### <a name="spec_deletionMode"></a>4.3. Property `deletionMode`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Policy-level deletion mode; `null` ⇒ defer to the destination/global cascade.

| Any of(Option)                              |
| ------------------------------------------- |
| [DeletionMode](#spec_deletionMode_anyOf_i0) |
| [item 1](#spec_deletionMode_anyOf_i1)       |

#### <a name="spec_deletionMode_anyOf_i0"></a>4.3.1. Property `DeletionMode`

**Title:** DeletionMode

|                |                      |
| -------------- | -------------------- |
| **Type**       | `enum (of string)`   |
| **Required**   | No                   |
| **Defined in** | #/$defs/DeletionMode |

Must be one of:
* "purge"
* "mark"

#### <a name="spec_deletionMode_anyOf_i1"></a>4.3.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

### <a name="spec_admit"></a>4.4. Property `admit`

**Title:** Admit

|              |           |
| ------------ | --------- |
| **Type**     | `boolean` |
| **Required** | No        |
| **Default**  | `false`   |

**Description:** This policy admits what it places: knock also signs each image (`cosign sign`) with the `KNOCK_ATTEST_*` signer, after its attestations. Only a judged image is admitted, so the policy is applied with `--apply-plan`, each operation naming the report it was judged on. Refused on a git source, which nothing judges. Opt-in because a signature is never removed from a version in service. Requires a configured signer.

### <a name="spec_defaults"></a>4.5. Property `defaults`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Defaults inherited by every import.

| Any of(Option)                      |
| ----------------------------------- |
| [Defaults](#spec_defaults_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i1)   |

#### <a name="spec_defaults_anyOf_i0"></a>4.5.1. Property `Defaults`

**Title:** Defaults

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Not allowed      |
| **Defined in**            | #/$defs/Defaults |

| Property                                                | Pattern | Type        | Deprecated | Definition | Title/Description                                                                                                                                                                                                                                                                        |
| ------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| - [destinations](#spec_defaults_anyOf_i0_destinations ) | No      | Combination | No         | -          | Destinations                                                                                                                                                                                                                                                                             |
| - [transform](#spec_defaults_anyOf_i0_transform )       | No      | Combination | No         | -          | Transform                                                                                                                                                                                                                                                                                |
| - [remediate](#spec_defaults_anyOf_i0_remediate )       | No      | Combination | No         | -          | Remediate                                                                                                                                                                                                                                                                                |
| - [archive](#spec_defaults_anyOf_i0_archive )           | No      | Combination | No         | -          | Default retention policy for every import.                                                                                                                                                                                                                                               |
| - [tags](#spec_defaults_anyOf_i0_tags )                 | No      | Combination | No         | -          | Default tag-selection rules for every import.                                                                                                                                                                                                                                            |
| - [platforms](#spec_defaults_anyOf_i0_platforms )       | No      | Combination | No         | -          | Platforms                                                                                                                                                                                                                                                                                |
| - [owners](#spec_defaults_anyOf_i0_owners )             | No      | Combination | No         | -          | Owners                                                                                                                                                                                                                                                                                   |
| - [vendor](#spec_defaults_anyOf_i0_vendor )             | No      | Combination | No         | -          | Vendor                                                                                                                                                                                                                                                                                   |
| - [probe](#spec_defaults_anyOf_i0_probe )               | No      | Combination | No         | -          | Default probe for every import. Run guard for a rebuild: required when the effective transform lists a behavior-altering step (\`setUser\`, \`removePackages\`), accepted otherwise, and run after every rebuild. Not part of the transform version: changing it alone plans no rebuild. |

##### <a name="spec_defaults_anyOf_i0_destinations"></a>4.5.1.1. Property `destinations`

**Title:** Destinations

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Default destinations for every import.

| Any of(Option)                                          |
| ------------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_destinations_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_destinations_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_destinations_anyOf_i0"></a>4.5.1.1.1. Property `item 0`

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | No      |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                    | Description |
| ------------------------------------------------------------------ | ----------- |
| [Destination](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items) | -           |

###### <a name="spec_defaults_anyOf_i0_destinations_anyOf_i0_items"></a>4.5.1.1.1.1. Destination

**Title:** Destination

|                           |                     |
| ------------------------- | ------------------- |
| **Type**                  | `object`            |
| **Required**              | No                  |
| **Additional properties** | Not allowed         |
| **Defined in**            | #/$defs/Destination |

| Property                                                                        | Pattern | Type        | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| - [registry](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items_registry )     | No      | Combination | No         | -          | Registry          |
| + [project](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items_project )       | No      | string      | No         | -          | Project           |
| + [repository](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items_repository ) | No      | string      | No         | -          | Repository        |

###### <a name="spec_defaults_anyOf_i0_destinations_anyOf_i0_items_registry"></a>4.5.1.1.1.1.1. Property `registry`

**Title:** Registry

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Logical registry name from the roster; may be omitted iff exactly one registry is configured.

| Any of(Option)                                                                  |
| ------------------------------------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items_registry_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items_registry_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_destinations_anyOf_i0_items_registry_anyOf_i0"></a>4.5.1.1.1.1.1.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_destinations_anyOf_i0_items_registry_anyOf_i1"></a>4.5.1.1.1.1.1.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

###### <a name="spec_defaults_anyOf_i0_destinations_anyOf_i0_items_project"></a>4.5.1.1.1.1.2. Property `project`

**Title:** Project

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Destination project / namespace.

###### <a name="spec_defaults_anyOf_i0_destinations_anyOf_i0_items_repository"></a>4.5.1.1.1.1.3. Property `repository`

**Title:** Repository

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Destination repository.

###### <a name="spec_defaults_anyOf_i0_destinations_anyOf_i1"></a>4.5.1.1.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_defaults_anyOf_i0_transform"></a>4.5.1.2. Property `transform`

**Title:** Transform

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Default transform steps for every import.

| Any of(Option)                                       |
| ---------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_transform_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_transform_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0"></a>4.5.1.2.1. Property `item 0`

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | No      |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                   | Description |
| ----------------------------------------------------------------- | ----------- |
| [TransformStep](#spec_defaults_anyOf_i0_transform_anyOf_i0_items) | -           |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items"></a>4.5.1.2.1.1. TransformStep

|                           |                       |
| ------------------------- | --------------------- |
| **Type**                  | `combining`           |
| **Required**              | No                    |
| **Additional properties** | Any type allowed      |
| **Defined in**            | #/$defs/TransformStep |

| One of(Option)                                                      |
| ------------------------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i1) |
| [item 2](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i2) |
| [item 3](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i3) |
| [item 4](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i4) |
| [item 5](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5) |
| [item 6](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6) |
| [item 7](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i7) |
| [item 8](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8) |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0"></a>4.5.1.2.1.1.1. Property `item 0`

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                                                                          | Pattern | Type   | Deprecated | Definition | Title/Description |
| --------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [injectCA](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0_injectCA ) | No      | object | No         | -          | _InjectCAParams   |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0_injectCA"></a>4.5.1.2.1.1.1.1. Property `injectCA`

**Title:** _InjectCAParams

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | Yes         |
| **Additional properties** | Not allowed |

| Property                                                                             | Pattern | Type            | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------------ | ------- | --------------- | ---------- | ---------- | ----------------- |
| + [certs](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0_injectCA_certs ) | No      | array of string | No         | -          | Certs             |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0_injectCA_certs"></a>4.5.1.2.1.1.1.1.1. Property `certs`

**Title:** Certs

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | Yes               |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | 1                  |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                               | Description |
| --------------------------------------------------------------------------------------------- | ----------- |
| [certs items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0_injectCA_certs_items) | -           |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i0_injectCA_certs_items"></a>4.5.1.2.1.1.1.1.1.1. certs items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i1"></a>4.5.1.2.1.1.2. Property `item 1`

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                                                                                                    | Pattern | Type   | Deprecated | Definition | Title/Description            |
| ----------------------------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ---------------------------- |
| + [rewritePackageSources](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i1_rewritePackageSources ) | No      | object | No         | -          | _RewritePackageSourcesParams |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i1_rewritePackageSources"></a>4.5.1.2.1.1.2.1. Property `rewritePackageSources`

**Title:** _RewritePackageSourcesParams

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | Yes         |
| **Additional properties** | Not allowed |

| Property                                                                                            | Pattern | Type   | Deprecated | Definition | Title/Description |
| --------------------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [mirror](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i1_rewritePackageSources_mirror ) | No      | string | No         | -          | Mirror            |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i1_rewritePackageSources_mirror"></a>4.5.1.2.1.1.2.1.1. Property `mirror`

**Title:** Mirror

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

| Restrictions   |   |
| -------------- | - |
| **Min length** | 1 |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i2"></a>4.5.1.2.1.1.3. Property `item 2`

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                                                                                | Pattern | Type   | Deprecated | Definition | Title/Description  |
| --------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ------------------ |
| + [setTimezone](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i2_setTimezone ) | No      | object | No         | -          | _SetTimezoneParams |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i2_setTimezone"></a>4.5.1.2.1.1.3.1. Property `setTimezone`

**Title:** _SetTimezoneParams

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | Yes         |
| **Additional properties** | Not allowed |

| Property                                                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [zone](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i2_setTimezone_zone ) | No      | string | No         | -          | Zone              |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i2_setTimezone_zone"></a>4.5.1.2.1.1.3.1.1. Property `zone`

**Title:** Zone

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

| Restrictions   |   |
| -------------- | - |
| **Min length** | 1 |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i3"></a>4.5.1.2.1.1.4. Property `item 3`

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                                                                                        | Pattern | Type   | Deprecated | Definition | Title/Description            |
| ----------------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ---------------------------- |
| + [upgradePackages](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i3_upgradePackages ) | No      | object | No         | -          | _UpgradePackagesPolicyParams |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i3_upgradePackages"></a>4.5.1.2.1.1.4.1. Property `upgradePackages`

**Title:** _UpgradePackagesPolicyParams

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | Yes              |
| **Additional properties** | Any type allowed |

**Description:** A policy declares the step bare: the epoch comes with the plan's remediation order.

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i4"></a>4.5.1.2.1.1.5. Property `item 4`

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                                                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [dropSetuid](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i4_dropSetuid ) | No      | object | No         | -          | _DropSetuidParams |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i4_dropSetuid"></a>4.5.1.2.1.1.5.1. Property `dropSetuid`

**Title:** _DropSetuidParams

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | Yes              |
| **Additional properties** | Any type allowed |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5"></a>4.5.1.2.1.1.6. Property `item 5`

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                                                                                      | Pattern | Type   | Deprecated | Definition | Title/Description     |
| --------------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | --------------------- |
| + [setHealthcheck](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck ) | No      | object | No         | -          | _SetHealthcheckParams |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck"></a>4.5.1.2.1.1.6.1. Property `setHealthcheck`

**Title:** _SetHealthcheckParams

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | Yes         |
| **Additional properties** | Not allowed |

| Property                                                                                         | Pattern | Type            | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------------------------ | ------- | --------------- | ---------- | ---------- | ----------------- |
| + [command](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_command )   | No      | array of string | No         | -          | Command           |
| - [interval](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_interval ) | No      | Combination     | No         | -          | Interval          |
| - [timeout](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_timeout )   | No      | Combination     | No         | -          | Timeout           |
| - [retries](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_retries )   | No      | Combination     | No         | -          | Retries           |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_command"></a>4.5.1.2.1.1.6.1.1. Property `command`

**Title:** Command

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | Yes               |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | 1                  |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                                         | Description |
| ------------------------------------------------------------------------------------------------------- | ----------- |
| [command items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_command_items) | -           |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_command_items"></a>4.5.1.2.1.1.6.1.1.1. command items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_interval"></a>4.5.1.2.1.1.6.1.2. Property `interval`

**Title:** Interval

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                                                                                       |
| ---------------------------------------------------------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_interval_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_interval_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_interval_anyOf_i0"></a>4.5.1.2.1.1.6.1.2.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

| Restrictions                      |                                                                                                        |
| --------------------------------- | ------------------------------------------------------------------------------------------------------ |
| **Must match regular expression** | ```^[0-9]+(ms\|s\|m\|h)$``` [Test](https://regex101.com/?regex=%5E%5B0-9%5D%2B%28ms%7Cs%7Cm%7Ch%29%24) |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_interval_anyOf_i1"></a>4.5.1.2.1.1.6.1.2.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_timeout"></a>4.5.1.2.1.1.6.1.3. Property `timeout`

**Title:** Timeout

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                                                                                      |
| --------------------------------------------------------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_timeout_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_timeout_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_timeout_anyOf_i0"></a>4.5.1.2.1.1.6.1.3.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

| Restrictions                      |                                                                                                        |
| --------------------------------- | ------------------------------------------------------------------------------------------------------ |
| **Must match regular expression** | ```^[0-9]+(ms\|s\|m\|h)$``` [Test](https://regex101.com/?regex=%5E%5B0-9%5D%2B%28ms%7Cs%7Cm%7Ch%29%24) |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_timeout_anyOf_i1"></a>4.5.1.2.1.1.6.1.3.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_retries"></a>4.5.1.2.1.1.6.1.4. Property `retries`

**Title:** Retries

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                                                                                      |
| --------------------------------------------------------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_retries_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_retries_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_retries_anyOf_i0"></a>4.5.1.2.1.1.6.1.4.1. Property `item 0`

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |

| Restrictions |        |
| ------------ | ------ |
| **Minimum**  | &ge; 1 |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i5_setHealthcheck_retries_anyOf_i1"></a>4.5.1.2.1.1.6.1.4.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6"></a>4.5.1.2.1.1.7. Property `item 6`

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                                                                            | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [setLabels](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6_setLabels ) | No      | object | No         | -          | _SetLabelsParams  |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6_setLabels"></a>4.5.1.2.1.1.7.1. Property `setLabels`

**Title:** _SetLabelsParams

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | Yes         |
| **Additional properties** | Not allowed |

| Property                                                                                | Pattern | Type   | Deprecated | Definition | Title/Description |
| --------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [labels](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6_setLabels_labels ) | No      | object | No         | -          | Labels            |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6_setLabels_labels"></a>4.5.1.2.1.1.7.1.1. Property `labels`

**Title:** Labels

|                           |                                                                                                                                                        |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Type**                  | `object`                                                                                                                                               |
| **Required**              | Yes                                                                                                                                                    |
| **Additional properties** | [Each additional property must conform to the schema](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6_setLabels_labels_additionalProperties) |

| Property                                                                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6_setLabels_labels_additionalProperties ) | No      | string | No         | -          | -                 |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i6_setLabels_labels_additionalProperties"></a>4.5.1.2.1.1.7.1.1.1. Property `additionalProperties`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i7"></a>4.5.1.2.1.1.8. Property `item 7`

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                                                                        | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [setUser](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i7_setUser ) | No      | object | No         | -          | _SetUserParams    |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i7_setUser"></a>4.5.1.2.1.1.8.1. Property `setUser`

**Title:** _SetUserParams

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | Yes         |
| **Additional properties** | Not allowed |

| Property                                                                          | Pattern | Type   | Deprecated | Definition | Title/Description |
| --------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [user](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i7_setUser_user ) | No      | string | No         | -          | User              |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i7_setUser_user"></a>4.5.1.2.1.1.8.1.1. Property `user`

**Title:** User

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8"></a>4.5.1.2.1.1.9. Property `item 8`

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                                                                                      | Pattern | Type   | Deprecated | Definition | Title/Description     |
| --------------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | --------------------- |
| + [removePackages](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8_removePackages ) | No      | object | No         | -          | _RemovePackagesParams |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8_removePackages"></a>4.5.1.2.1.1.9.1. Property `removePackages`

**Title:** _RemovePackagesParams

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | Yes         |
| **Additional properties** | Not allowed |

| Property                                                                                         | Pattern | Type            | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------------------------ | ------- | --------------- | ---------- | ---------- | ----------------- |
| + [packages](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8_removePackages_packages ) | No      | array of string | No         | -          | Packages          |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8_removePackages_packages"></a>4.5.1.2.1.1.9.1.1. Property `packages`

**Title:** Packages

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | Yes               |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | 1                  |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                                           | Description |
| --------------------------------------------------------------------------------------------------------- | ----------- |
| [packages items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8_removePackages_packages_items) | -           |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i0_items_oneOf_i8_removePackages_packages_items"></a>4.5.1.2.1.1.9.1.1.1. packages items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_transform_anyOf_i1"></a>4.5.1.2.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_defaults_anyOf_i0_remediate"></a>4.5.1.3. Property `remediate`

**Title:** Remediate

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Default remediation steps for every import. Applied only to an operation the reconcile plan orders remediated (`remediate: {epoch}`), after the transform steps; `transform` steps are applied to every rebuild. Accepts `upgradePackages`, `rewritePackageSources` and `setUser`, last; `setUser` applies to a source that runs as root only, and is skipped, and recorded as skipped, on any other.

| Any of(Option)                                       |
| ---------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_remediate_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_remediate_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_remediate_anyOf_i0"></a>4.5.1.3.1. Property `item 0`

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | No      |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                   | Description |
| ----------------------------------------------------------------- | ----------- |
| [TransformStep](#spec_defaults_anyOf_i0_remediate_anyOf_i0_items) | -           |

###### <a name="spec_defaults_anyOf_i0_remediate_anyOf_i0_items"></a>4.5.1.3.1.1. TransformStep

|                           |                                                                                                     |
| ------------------------- | --------------------------------------------------------------------------------------------------- |
| **Type**                  | `combining`                                                                                         |
| **Required**              | No                                                                                                  |
| **Additional properties** | Any type allowed                                                                                    |
| **Same definition as**    | [spec_defaults_anyOf_i0_transform_anyOf_i0_items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items) |

###### <a name="spec_defaults_anyOf_i0_remediate_anyOf_i1"></a>4.5.1.3.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_defaults_anyOf_i0_archive"></a>4.5.1.4. Property `archive`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Default retention policy for every import.

| Any of(Option)                                      |
| --------------------------------------------------- |
| [Archive](#spec_defaults_anyOf_i0_archive_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_archive_anyOf_i1)  |

###### <a name="spec_defaults_anyOf_i0_archive_anyOf_i0"></a>4.5.1.4.1. Property `Archive`

**Title:** Archive

|                           |                 |
| ------------------------- | --------------- |
| **Type**                  | `object`        |
| **Required**              | No              |
| **Additional properties** | Not allowed     |
| **Defined in**            | #/$defs/Archive |

| Property                                                                   | Pattern | Type        | Deprecated | Definition | Title/Description |
| -------------------------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| - [keep](#spec_defaults_anyOf_i0_archive_anyOf_i0_keep )                   | No      | Combination | No         | -          | Keep              |
| - [olderThanDays](#spec_defaults_anyOf_i0_archive_anyOf_i0_olderThanDays ) | No      | Combination | No         | -          | Olderthandays     |

###### <a name="spec_defaults_anyOf_i0_archive_anyOf_i0_keep"></a>4.5.1.4.1.1. Property `keep`

**Title:** Keep

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Retain the N most-recently-imported tags of each stream.

| Any of(Option)                                                   |
| ---------------------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_archive_anyOf_i0_keep_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_archive_anyOf_i0_keep_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_archive_anyOf_i0_keep_anyOf_i0"></a>4.5.1.4.1.1.1. Property `item 0`

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |

###### <a name="spec_defaults_anyOf_i0_archive_anyOf_i0_keep_anyOf_i1"></a>4.5.1.4.1.1.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

###### <a name="spec_defaults_anyOf_i0_archive_anyOf_i0_olderThanDays"></a>4.5.1.4.1.2. Property `olderThanDays`

**Title:** Olderthandays

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Of the surplus, only mark tags older than this many days (both conditions hold).

| Any of(Option)                                                            |
| ------------------------------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_archive_anyOf_i0_olderThanDays_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_archive_anyOf_i0_olderThanDays_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_archive_anyOf_i0_olderThanDays_anyOf_i0"></a>4.5.1.4.1.2.1. Property `item 0`

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |

###### <a name="spec_defaults_anyOf_i0_archive_anyOf_i0_olderThanDays_anyOf_i1"></a>4.5.1.4.1.2.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

###### <a name="spec_defaults_anyOf_i0_archive_anyOf_i1"></a>4.5.1.4.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_defaults_anyOf_i0_tags"></a>4.5.1.5. Property `tags`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Default tag-selection rules for every import.

| Any of(Option)                                        |
| ----------------------------------------------------- |
| [TagSelection](#spec_defaults_anyOf_i0_tags_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_tags_anyOf_i1)       |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0"></a>4.5.1.5.1. Property `TagSelection`

**Title:** TagSelection

|                           |                      |
| ------------------------- | -------------------- |
| **Type**                  | `object`             |
| **Required**              | No                   |
| **Additional properties** | Not allowed          |
| **Defined in**            | #/$defs/TagSelection |

| Property                                                              | Pattern | Type            | Deprecated | Definition | Title/Description |
| --------------------------------------------------------------------- | ------- | --------------- | ---------- | ---------- | ----------------- |
| - [includeRegex](#spec_defaults_anyOf_i0_tags_anyOf_i0_includeRegex ) | No      | Combination     | No         | -          | Includeregex      |
| - [excludeRegex](#spec_defaults_anyOf_i0_tags_anyOf_i0_excludeRegex ) | No      | array of string | No         | -          | Excluderegex      |
| - [semverOnly](#spec_defaults_anyOf_i0_tags_anyOf_i0_semverOnly )     | No      | boolean         | No         | -          | Semveronly        |
| - [names](#spec_defaults_anyOf_i0_tags_anyOf_i0_names )               | No      | array of string | No         | -          | Names             |
| - [aliases](#spec_defaults_anyOf_i0_tags_anyOf_i0_aliases )           | No      | array of string | No         | -          | Aliases           |
| - [pins](#spec_defaults_anyOf_i0_tags_anyOf_i0_pins )                 | No      | object          | No         | -          | Pins              |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_includeRegex"></a>4.5.1.5.1.1. Property `includeRegex`

**Title:** Includeregex

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Only tags matching this regex are selected (applied before excludes).

| Any of(Option)                                                        |
| --------------------------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_tags_anyOf_i0_includeRegex_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_tags_anyOf_i0_includeRegex_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_includeRegex_anyOf_i0"></a>4.5.1.5.1.1.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_includeRegex_anyOf_i1"></a>4.5.1.5.1.1.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_excludeRegex"></a>4.5.1.5.1.2. Property `excludeRegex`

**Title:** Excluderegex

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | No                |

**Description:** Tags matching any of these regexes are dropped.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                | Description |
| ------------------------------------------------------------------------------ | ----------- |
| [excludeRegex items](#spec_defaults_anyOf_i0_tags_anyOf_i0_excludeRegex_items) | -           |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_excludeRegex_items"></a>4.5.1.5.1.2.1. excludeRegex items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_semverOnly"></a>4.5.1.5.1.3. Property `semverOnly`

**Title:** Semveronly

|              |           |
| ------------ | --------- |
| **Type**     | `boolean` |
| **Required** | No        |
| **Default**  | `true`    |

**Description:** Keep only tags parseable as semver (drops `latest`, date tags, …).

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_names"></a>4.5.1.5.1.4. Property `names`

**Title:** Names

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | No                |

**Description:** Explicit tag names to always include.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                  | Description |
| ---------------------------------------------------------------- | ----------- |
| [names items](#spec_defaults_anyOf_i0_tags_anyOf_i0_names_items) | -           |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_names_items"></a>4.5.1.5.1.4.1. names items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_aliases"></a>4.5.1.5.1.5. Property `aliases`

**Title:** Aliases

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | No                |

**Description:** Moving-tag alias templates (e.g. `{major}.{minor}`, `latest`) re-pointed every run.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                      | Description |
| -------------------------------------------------------------------- | ----------- |
| [aliases items](#spec_defaults_anyOf_i0_tags_anyOf_i0_aliases_items) | -           |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_aliases_items"></a>4.5.1.5.1.5.1. aliases items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_pins"></a>4.5.1.5.1.6. Property `pins`

**Title:** Pins

|                           |                                                                                                                        |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                                                               |
| **Required**              | No                                                                                                                     |
| **Additional properties** | [Each additional property must conform to the schema](#spec_defaults_anyOf_i0_tags_anyOf_i0_pins_additionalProperties) |

**Description:** Tag → the digest it must still resolve to upstream (e.g. the digest an evaluator judged). A pin constrains a selected tag, it never selects one. When the upstream digest differs, the tag is withheld for the run — not imported, updated, signed nor deleted — and reported as `pin_mismatch`; when it matches, the tag is updated without waiting out the digest-stability window.

| Property                                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ---------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#spec_defaults_anyOf_i0_tags_anyOf_i0_pins_additionalProperties ) | No      | string | No         | -          | -                 |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i0_pins_additionalProperties"></a>4.5.1.5.1.6.1. Property `additionalProperties`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

| Restrictions                      |                                                                                                                                                                    |
| --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Must match regular expression** | ```^(sha256:[0-9a-f]{64}\|sha512:[0-9a-f]{128})$``` [Test](https://regex101.com/?regex=%5E%28sha256%3A%5B0-9a-f%5D%7B64%7D%7Csha512%3A%5B0-9a-f%5D%7B128%7D%29%24) |

###### <a name="spec_defaults_anyOf_i0_tags_anyOf_i1"></a>4.5.1.5.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_defaults_anyOf_i0_platforms"></a>4.5.1.6. Property `platforms`

**Title:** Platforms

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Default platforms for every import. OCI platforms (`os/arch[/variant]`, no duplicates). On an import with `transform` steps, the rebuild builds every listed platform into one OCI index, in this order; absent, it builds the single `KNOCK_BUILD_PLATFORM`. A source tag that lacks a listed platform is refused, never narrowed.

| Any of(Option)                                       |
| ---------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_platforms_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_platforms_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_platforms_anyOf_i0"></a>4.5.1.6.1. Property `item 0`

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | No                |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                  | Description |
| ---------------------------------------------------------------- | ----------- |
| [item 0 items](#spec_defaults_anyOf_i0_platforms_anyOf_i0_items) | -           |

###### <a name="spec_defaults_anyOf_i0_platforms_anyOf_i0_items"></a>4.5.1.6.1.1. item 0 items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

| Restrictions                      |                                                                                                                                                       |
| --------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^[a-z0-9_]+/[a-z0-9_]+(/[a-z0-9_]+)?$``` [Test](https://regex101.com/?regex=%5E%5Ba-z0-9_%5D%2B%2F%5Ba-z0-9_%5D%2B%28%2F%5Ba-z0-9_%5D%2B%29%3F%24) |

###### <a name="spec_defaults_anyOf_i0_platforms_anyOf_i1"></a>4.5.1.6.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_defaults_anyOf_i0_owners"></a>4.5.1.7. Property `owners`

**Title:** Owners

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Default owners (Backstage entity refs) for every import.

| Any of(Option)                                    |
| ------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_owners_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_owners_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_owners_anyOf_i0"></a>4.5.1.7.1. Property `item 0`

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | No                |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                               | Description |
| ------------------------------------------------------------- | ----------- |
| [item 0 items](#spec_defaults_anyOf_i0_owners_anyOf_i0_items) | -           |

###### <a name="spec_defaults_anyOf_i0_owners_anyOf_i0_items"></a>4.5.1.7.1.1. item 0 items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_owners_anyOf_i1"></a>4.5.1.7.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_defaults_anyOf_i0_vendor"></a>4.5.1.8. Property `vendor`

**Title:** Vendor

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Default vendor for every import, stamped as `org.opencontainers.image.vendor` (the rebuilding organization).

| Any of(Option)                                    |
| ------------------------------------------------- |
| [item 0](#spec_defaults_anyOf_i0_vendor_anyOf_i0) |
| [item 1](#spec_defaults_anyOf_i0_vendor_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_vendor_anyOf_i0"></a>4.5.1.8.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_vendor_anyOf_i1"></a>4.5.1.8.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_defaults_anyOf_i0_probe"></a>4.5.1.9. Property `probe`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Default probe for every import. Run guard for a rebuild: required when the effective transform lists a behavior-altering step (`setUser`, `removePackages`), accepted otherwise, and run after every rebuild. Not part of the transform version: changing it alone plans no rebuild.

| Any of(Option)                                   |
| ------------------------------------------------ |
| [Probe](#spec_defaults_anyOf_i0_probe_anyOf_i0)  |
| [item 1](#spec_defaults_anyOf_i0_probe_anyOf_i1) |

###### <a name="spec_defaults_anyOf_i0_probe_anyOf_i0"></a>4.5.1.9.1. Property `Probe`

**Title:** Probe

|                           |               |
| ------------------------- | ------------- |
| **Type**                  | `object`      |
| **Required**              | No            |
| **Additional properties** | Not allowed   |
| **Defined in**            | #/$defs/Probe |

**Description:** A command that must exit 0 inside a rebuilt image before knock keeps it.

| Property                                                     | Pattern | Type            | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------ | ------- | --------------- | ---------- | ---------- | ----------------- |
| + [command](#spec_defaults_anyOf_i0_probe_anyOf_i0_command ) | No      | array of string | No         | -          | Command           |

###### <a name="spec_defaults_anyOf_i0_probe_anyOf_i0_command"></a>4.5.1.9.1.1. Property `command`

**Title:** Command

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | Yes               |

**Description:** Exec-form command (no shell) run inside the rebuilt image, by digest, as the user its config declares, on every platform built. Exit 0 ⇒ the operation goes on to stamping, SBOM and attestation; anything else fails it, and nothing is listed, tagged or signed.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | 1                  |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                       | Description |
| --------------------------------------------------------------------- | ----------- |
| [command items](#spec_defaults_anyOf_i0_probe_anyOf_i0_command_items) | -           |

###### <a name="spec_defaults_anyOf_i0_probe_anyOf_i0_command_items"></a>4.5.1.9.1.1.1. command items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_defaults_anyOf_i0_probe_anyOf_i1"></a>4.5.1.9.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="spec_defaults_anyOf_i1"></a>4.5.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

### <a name="spec_template"></a>4.6. Property `template`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Template for every import. As in a Kubernetes Deployment, describes what the policy creates. Changing it alone places nothing again: an artifact already placed keeps its annotations until its next placement.

| Any of(Option)                      |
| ----------------------------------- |
| [Template](#spec_template_anyOf_i0) |
| [item 1](#spec_template_anyOf_i1)   |

#### <a name="spec_template_anyOf_i0"></a>4.6.1. Property `Template`

**Title:** Template

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Not allowed      |
| **Defined in**            | #/$defs/Template |

| Property                                        | Pattern | Type   | Deprecated | Definition                  | Title/Description |
| ----------------------------------------------- | ------- | ------ | ---------- | --------------------------- | ----------------- |
| + [metadata](#spec_template_anyOf_i0_metadata ) | No      | object | No         | In #/$defs/TemplateMetadata | TemplateMetadata  |

##### <a name="spec_template_anyOf_i0_metadata"></a>4.6.1.1. Property `metadata`

**Title:** TemplateMetadata

|                           |                          |
| ------------------------- | ------------------------ |
| **Type**                  | `object`                 |
| **Required**              | Yes                      |
| **Additional properties** | Not allowed              |
| **Defined in**            | #/$defs/TemplateMetadata |

**Description:** Metadata of each placed artifact, not of the policy.

| Property                                                       | Pattern | Type   | Deprecated | Definition | Title/Description |
| -------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [annotations](#spec_template_anyOf_i0_metadata_annotations ) | No      | object | No         | -          | Annotations       |

###### <a name="spec_template_anyOf_i0_metadata_annotations"></a>4.6.1.1.1. Property `annotations`

**Title:** Annotations

|                           |                                                                                                                          |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| **Type**                  | `object`                                                                                                                 |
| **Required**              | Yes                                                                                                                      |
| **Additional properties** | [Each additional property must conform to the schema](#spec_template_anyOf_i0_metadata_annotations_additionalProperties) |

**Description:** Manifest annotations knock copies as is onto what it places, next to its own stamp. The one accepted key is `org.opencontainers.image.source`: the `https://` URL of the source code, refused with a git source, whose URL knock stamps itself. A value is 1 to 1024 characters, without control characters.

| Property                                                                                                        | Pattern | Type        | Deprecated | Definition | Title/Description |
| --------------------------------------------------------------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| - [org.opencontainers.image.source](#spec_template_anyOf_i0_metadata_annotations_orgopencontainersimagesource ) | No      | object      | No         | -          | -                 |
| - [](#spec_template_anyOf_i0_metadata_annotations_additionalProperties )                                        | No      | Combination | No         | -          | -                 |

###### <a name="spec_template_anyOf_i0_metadata_annotations_orgopencontainersimagesource"></a>4.6.1.1.1.1. Property `org.opencontainers.image.source`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Any type allowed |

| Restrictions                      |                                                                                     |
| --------------------------------- | ----------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^https://\S+$``` [Test](https://regex101.com/?regex=%5Ehttps%3A%2F%2F%5CS%2B%24) |

###### <a name="spec_template_anyOf_i0_metadata_annotations_additionalProperties"></a>4.6.1.1.1.2. Property `additionalProperties`

|              |             |
| ------------ | ----------- |
| **Type**     | `combining` |
| **Required** | No          |

###### <a name="autogenerated_heading_2"></a>4.6.1.1.1.2.1. Must **not** be

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Any type allowed |

| Restrictions                      |                                                                                                                 |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```[\u0000-\u001f\u007f-\u009f]``` [Test](https://regex101.com/?regex=%5B%5Cu0000-%5Cu001f%5Cu007f-%5Cu009f%5D) |

| Restrictions   |      |
| -------------- | ---- |
| **Min length** | 1    |
| **Max length** | 1024 |

#### <a name="spec_template_anyOf_i1"></a>4.6.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

### <a name="spec_declarations"></a>4.7. Property `declarations`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** What the operator declares about every image the policy places, for regis to read. knock signs them in a `https://regis.dev/predicate/declarations/v1` attestation on every image it places, and attests again an image already placed when they change. Requires a configured signer, and a registry source.

| Any of(Option)                              |
| ------------------------------------------- |
| [Declarations](#spec_declarations_anyOf_i0) |
| [item 1](#spec_declarations_anyOf_i1)       |

#### <a name="spec_declarations_anyOf_i0"></a>4.7.1. Property `Declarations`

**Title:** Declarations

|                           |                      |
| ------------------------- | -------------------- |
| **Type**                  | `object`             |
| **Required**              | No                   |
| **Additional properties** | Not allowed          |
| **Defined in**            | #/$defs/Declarations |

| Property                                              | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [analyzers](#spec_declarations_anyOf_i0_analyzers ) | No      | object | No         | -          | Analyzers         |

##### <a name="spec_declarations_anyOf_i0_analyzers"></a>4.7.1.1. Property `analyzers`

**Title:** Analyzers

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Any type allowed |

**Description:** Inputs of regis analyzers, by analyzer then field, as regis `--meta analyzers.<analyzer>.<field>` takes them (`endoflife: {product: nodejs}`). Names are lower case; a value is 1 to 1024 characters, without control characters. knock does not check them against regis's schemas: regis does, when it reads the attestation.

| Property                                                                         | Pattern | Type   | Deprecated | Definition | Title/Description |
| -------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [^[a-z0-9]+([_-][a-z0-9]+)*$](#spec_declarations_anyOf_i0_analyzers_pattern1 ) | Yes     | object | No         | -          | -                 |

###### <a name="spec_declarations_anyOf_i0_analyzers_pattern1"></a>4.7.1.1.1. Pattern Property `^[a-z0-9]+([_-][a-z0-9]+)*$`
> All properties whose name matches the regular expression
```^[a-z0-9]+([_-][a-z0-9]+)*$``` ([Test](https://regex101.com/?regex=%5E%5Ba-z0-9%5D%2B%28%5B_-%5D%5Ba-z0-9%5D%2B%29%2A%24))
must respect the following conditions

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Any type allowed |

| Property                                                                                  | Pattern | Type        | Deprecated | Definition | Title/Description |
| ----------------------------------------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| - [^[a-z0-9]+([_-][a-z0-9]+)*$](#spec_declarations_anyOf_i0_analyzers_pattern1_pattern1 ) | Yes     | Combination | No         | -          | -                 |

###### <a name="spec_declarations_anyOf_i0_analyzers_pattern1_pattern1"></a>4.7.1.1.1.1. Pattern Property `^[a-z0-9]+([_-][a-z0-9]+)*$`
> All properties whose name matches the regular expression
```^[a-z0-9]+([_-][a-z0-9]+)*$``` ([Test](https://regex101.com/?regex=%5E%5Ba-z0-9%5D%2B%28%5B_-%5D%5Ba-z0-9%5D%2B%29%2A%24))
must respect the following conditions

|              |             |
| ------------ | ----------- |
| **Type**     | `combining` |
| **Required** | No          |

###### <a name="autogenerated_heading_3"></a>4.7.1.1.1.1.1. Must **not** be

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Any type allowed |

| Restrictions                      |                                                                                                                 |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```[\u0000-\u001f\u007f-\u009f]``` [Test](https://regex101.com/?regex=%5B%5Cu0000-%5Cu001f%5Cu007f-%5Cu009f%5D) |

| Restrictions   |      |
| -------------- | ---- |
| **Min length** | 1    |
| **Max length** | 1024 |

#### <a name="spec_declarations_anyOf_i1"></a>4.7.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

### <a name="spec_imports"></a>4.8. Property `imports`

**Title:** Imports

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | Yes     |

**Description:** One or more import profiles (at least one).

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | 1                  |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be      | Description |
| ------------------------------------ | ----------- |
| [ImportProfile](#spec_imports_items) | -           |

#### <a name="spec_imports_items"></a>4.8.1. ImportProfile

**Title:** ImportProfile

|                           |                       |
| ------------------------- | --------------------- |
| **Type**                  | `object`              |
| **Required**              | No                    |
| **Additional properties** | Not allowed           |
| **Defined in**            | #/$defs/ImportProfile |

| Property                                            | Pattern | Type        | Deprecated | Definition                                                     | Title/Description                                                                                                                                                                                                                                                                                                                                                                             |
| --------------------------------------------------- | ------- | ----------- | ---------- | -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| + [name](#spec_imports_items_name )                 | No      | string      | No         | -                                                              | Name                                                                                                                                                                                                                                                                                                                                                                                          |
| + [tags](#spec_imports_items_tags )                 | No      | object      | No         | Same as [TagSelection](#spec_defaults_anyOf_i0_tags_anyOf_i0 ) | TagSelection                                                                                                                                                                                                                                                                                                                                                                                  |
| - [destinations](#spec_imports_items_destinations ) | No      | Combination | No         | -                                                              | Destinations                                                                                                                                                                                                                                                                                                                                                                                  |
| - [transform](#spec_imports_items_transform )       | No      | Combination | No         | -                                                              | Transform                                                                                                                                                                                                                                                                                                                                                                                     |
| - [remediate](#spec_imports_items_remediate )       | No      | Combination | No         | -                                                              | Remediate                                                                                                                                                                                                                                                                                                                                                                                     |
| - [archive](#spec_imports_items_archive )           | No      | Combination | No         | -                                                              | Retention policy (overrides defaults).                                                                                                                                                                                                                                                                                                                                                        |
| - [platforms](#spec_imports_items_platforms )       | No      | Combination | No         | -                                                              | Platforms                                                                                                                                                                                                                                                                                                                                                                                     |
| - [variants](#spec_imports_items_variants )         | No      | Combination | No         | -                                                              | Variants                                                                                                                                                                                                                                                                                                                                                                                      |
| - [owners](#spec_imports_items_owners )             | No      | Combination | No         | -                                                              | Owners                                                                                                                                                                                                                                                                                                                                                                                        |
| - [vendor](#spec_imports_items_vendor )             | No      | Combination | No         | -                                                              | Vendor                                                                                                                                                                                                                                                                                                                                                                                        |
| - [probe](#spec_imports_items_probe )               | No      | Combination | No         | -                                                              | Probe (overrides defaults). Run guard for a rebuild: required when the effective transform lists a behavior-altering step (\`setUser\`, \`removePackages\`), accepted otherwise, and run after every rebuild. Not part of the transform version: changing it alone plans no rebuild.                                                                                                          |
| - [template](#spec_imports_items_template )         | No      | Combination | No         | -                                                              | Template of this import; its annotations override the policy's, key by key. An import can change a key of the policy, not remove it. As in a Kubernetes Deployment, describes what the policy creates. Changing it alone places nothing again: an artifact already placed keeps its annotations until its next placement.                                                                     |
| - [declarations](#spec_imports_items_declarations ) | No      | Combination | No         | -                                                              | Declarations of this import; a field overrides the policy's, analyzer by analyzer and field by field. An import can change a field of the policy, not remove it. knock signs them in a \`https://regis.dev/predicate/declarations/v1\` attestation on every image it places, and attests again an image already placed when they change. Requires a configured signer, and a registry source. |

##### <a name="spec_imports_items_name"></a>4.8.1.1. Property `name`

**Title:** Name

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Import name; part of the three-level policy/import/variant identity in the stamp.

##### <a name="spec_imports_items_tags"></a>4.8.1.2. Property `tags`

**Title:** TagSelection

|                           |                                                       |
| ------------------------- | ----------------------------------------------------- |
| **Type**                  | `object`                                              |
| **Required**              | Yes                                                   |
| **Additional properties** | Not allowed                                           |
| **Same definition as**    | [TagSelection](#spec_defaults_anyOf_i0_tags_anyOf_i0) |

**Description:** Tag-selection rules for this import.

##### <a name="spec_imports_items_destinations"></a>4.8.1.3. Property `destinations`

**Title:** Destinations

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Destinations (overrides defaults).

| Any of(Option)                                      |
| --------------------------------------------------- |
| [item 0](#spec_imports_items_destinations_anyOf_i0) |
| [item 1](#spec_imports_items_destinations_anyOf_i1) |

###### <a name="spec_imports_items_destinations_anyOf_i0"></a>4.8.1.3.1. Property `item 0`

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | No      |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                | Description |
| -------------------------------------------------------------- | ----------- |
| [Destination](#spec_imports_items_destinations_anyOf_i0_items) | -           |

###### <a name="spec_imports_items_destinations_anyOf_i0_items"></a>4.8.1.3.1.1. Destination

**Title:** Destination

|                           |                                                                    |
| ------------------------- | ------------------------------------------------------------------ |
| **Type**                  | `object`                                                           |
| **Required**              | No                                                                 |
| **Additional properties** | Not allowed                                                        |
| **Same definition as**    | [Destination](#spec_defaults_anyOf_i0_destinations_anyOf_i0_items) |

###### <a name="spec_imports_items_destinations_anyOf_i1"></a>4.8.1.3.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_imports_items_transform"></a>4.8.1.4. Property `transform`

**Title:** Transform

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Transform steps (overrides defaults).

| Any of(Option)                                   |
| ------------------------------------------------ |
| [item 0](#spec_imports_items_transform_anyOf_i0) |
| [item 1](#spec_imports_items_transform_anyOf_i1) |

###### <a name="spec_imports_items_transform_anyOf_i0"></a>4.8.1.4.1. Property `item 0`

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | No      |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                               | Description |
| ------------------------------------------------------------- | ----------- |
| [TransformStep](#spec_imports_items_transform_anyOf_i0_items) | -           |

###### <a name="spec_imports_items_transform_anyOf_i0_items"></a>4.8.1.4.1.1. TransformStep

|                           |                                                                                                     |
| ------------------------- | --------------------------------------------------------------------------------------------------- |
| **Type**                  | `combining`                                                                                         |
| **Required**              | No                                                                                                  |
| **Additional properties** | Any type allowed                                                                                    |
| **Same definition as**    | [spec_defaults_anyOf_i0_transform_anyOf_i0_items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items) |

###### <a name="spec_imports_items_transform_anyOf_i1"></a>4.8.1.4.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_imports_items_remediate"></a>4.8.1.5. Property `remediate`

**Title:** Remediate

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Remediation steps (overrides defaults). Applied only to an operation the reconcile plan orders remediated (`remediate: {epoch}`), after the transform steps; `transform` steps are applied to every rebuild. Accepts `upgradePackages`, `rewritePackageSources` and `setUser`, last; `setUser` applies to a source that runs as root only, and is skipped, and recorded as skipped, on any other.

| Any of(Option)                                   |
| ------------------------------------------------ |
| [item 0](#spec_imports_items_remediate_anyOf_i0) |
| [item 1](#spec_imports_items_remediate_anyOf_i1) |

###### <a name="spec_imports_items_remediate_anyOf_i0"></a>4.8.1.5.1. Property `item 0`

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | No      |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                               | Description |
| ------------------------------------------------------------- | ----------- |
| [TransformStep](#spec_imports_items_remediate_anyOf_i0_items) | -           |

###### <a name="spec_imports_items_remediate_anyOf_i0_items"></a>4.8.1.5.1.1. TransformStep

|                           |                                                                                                     |
| ------------------------- | --------------------------------------------------------------------------------------------------- |
| **Type**                  | `combining`                                                                                         |
| **Required**              | No                                                                                                  |
| **Additional properties** | Any type allowed                                                                                    |
| **Same definition as**    | [spec_defaults_anyOf_i0_transform_anyOf_i0_items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items) |

###### <a name="spec_imports_items_remediate_anyOf_i1"></a>4.8.1.5.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_imports_items_archive"></a>4.8.1.6. Property `archive`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Retention policy (overrides defaults).

| Any of(Option)                                  |
| ----------------------------------------------- |
| [Archive](#spec_imports_items_archive_anyOf_i0) |
| [item 1](#spec_imports_items_archive_anyOf_i1)  |

###### <a name="spec_imports_items_archive_anyOf_i0"></a>4.8.1.6.1. Property `Archive`

**Title:** Archive

|                           |                                                     |
| ------------------------- | --------------------------------------------------- |
| **Type**                  | `object`                                            |
| **Required**              | No                                                  |
| **Additional properties** | Not allowed                                         |
| **Same definition as**    | [Archive](#spec_defaults_anyOf_i0_archive_anyOf_i0) |

###### <a name="spec_imports_items_archive_anyOf_i1"></a>4.8.1.6.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_imports_items_platforms"></a>4.8.1.7. Property `platforms`

**Title:** Platforms

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Platforms (overrides defaults). OCI platforms (`os/arch[/variant]`, no duplicates). On an import with `transform` steps, the rebuild builds every listed platform into one OCI index, in this order; absent, it builds the single `KNOCK_BUILD_PLATFORM`. A source tag that lacks a listed platform is refused, never narrowed.

| Any of(Option)                                   |
| ------------------------------------------------ |
| [item 0](#spec_imports_items_platforms_anyOf_i0) |
| [item 1](#spec_imports_items_platforms_anyOf_i1) |

###### <a name="spec_imports_items_platforms_anyOf_i0"></a>4.8.1.7.1. Property `item 0`

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | No                |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                              | Description |
| ------------------------------------------------------------ | ----------- |
| [item 0 items](#spec_imports_items_platforms_anyOf_i0_items) | -           |

###### <a name="spec_imports_items_platforms_anyOf_i0_items"></a>4.8.1.7.1.1. item 0 items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

| Restrictions                      |                                                                                                                                                       |
| --------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^[a-z0-9_]+/[a-z0-9_]+(/[a-z0-9_]+)?$``` [Test](https://regex101.com/?regex=%5E%5Ba-z0-9_%5D%2B%2F%5Ba-z0-9_%5D%2B%28%2F%5Ba-z0-9_%5D%2B%29%3F%24) |

###### <a name="spec_imports_items_platforms_anyOf_i1"></a>4.8.1.7.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_imports_items_variants"></a>4.8.1.8. Property `variants`

**Title:** Variants

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Variants to fan this import into.

| Any of(Option)                                  |
| ----------------------------------------------- |
| [item 0](#spec_imports_items_variants_anyOf_i0) |
| [item 1](#spec_imports_items_variants_anyOf_i1) |

###### <a name="spec_imports_items_variants_anyOf_i0"></a>4.8.1.8.1. Property `item 0`

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | No      |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                        | Description |
| ------------------------------------------------------ | ----------- |
| [Variant](#spec_imports_items_variants_anyOf_i0_items) | -           |

###### <a name="spec_imports_items_variants_anyOf_i0_items"></a>4.8.1.8.1.1. Variant

**Title:** Variant

|                           |                 |
| ------------------------- | --------------- |
| **Type**                  | `object`        |
| **Required**              | No              |
| **Additional properties** | Not allowed     |
| **Defined in**            | #/$defs/Variant |

| Property                                                              | Pattern | Type        | Deprecated | Definition | Title/Description |
| --------------------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| + [name](#spec_imports_items_variants_anyOf_i0_items_name )           | No      | string      | No         | -          | Name              |
| - [suffix](#spec_imports_items_variants_anyOf_i0_items_suffix )       | No      | string      | No         | -          | Suffix            |
| - [transform](#spec_imports_items_variants_anyOf_i0_items_transform ) | No      | Combination | No         | -          | Transform         |
| - [remediate](#spec_imports_items_variants_anyOf_i0_items_remediate ) | No      | Combination | No         | -          | Remediate         |

###### <a name="spec_imports_items_variants_anyOf_i0_items_name"></a>4.8.1.8.1.1.1. Property `name`

**Title:** Name

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Variant name.

###### <a name="spec_imports_items_variants_anyOf_i0_items_suffix"></a>4.8.1.8.1.1.2. Property `suffix`

**Title:** Suffix

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |
| **Default**  | `""`     |

**Description:** Tag suffix appended for this variant, e.g. `-eu`.

###### <a name="spec_imports_items_variants_anyOf_i0_items_transform"></a>4.8.1.8.1.1.3. Property `transform`

**Title:** Transform

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Per-variant transform; `null` ⇒ inherit the resolved transform.

| Any of(Option)                                                           |
| ------------------------------------------------------------------------ |
| [item 0](#spec_imports_items_variants_anyOf_i0_items_transform_anyOf_i0) |
| [item 1](#spec_imports_items_variants_anyOf_i0_items_transform_anyOf_i1) |

###### <a name="spec_imports_items_variants_anyOf_i0_items_transform_anyOf_i0"></a>4.8.1.8.1.1.3.1. Property `item 0`

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | No      |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                       | Description |
| ------------------------------------------------------------------------------------- | ----------- |
| [TransformStep](#spec_imports_items_variants_anyOf_i0_items_transform_anyOf_i0_items) | -           |

###### <a name="spec_imports_items_variants_anyOf_i0_items_transform_anyOf_i0_items"></a>4.8.1.8.1.1.3.1.1. TransformStep

|                           |                                                                                                     |
| ------------------------- | --------------------------------------------------------------------------------------------------- |
| **Type**                  | `combining`                                                                                         |
| **Required**              | No                                                                                                  |
| **Additional properties** | Any type allowed                                                                                    |
| **Same definition as**    | [spec_defaults_anyOf_i0_transform_anyOf_i0_items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items) |

###### <a name="spec_imports_items_variants_anyOf_i0_items_transform_anyOf_i1"></a>4.8.1.8.1.1.3.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

###### <a name="spec_imports_items_variants_anyOf_i0_items_remediate"></a>4.8.1.8.1.1.4. Property `remediate`

**Title:** Remediate

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Per-variant remediation; `null` ⇒ inherit the resolved remediation.

| Any of(Option)                                                           |
| ------------------------------------------------------------------------ |
| [item 0](#spec_imports_items_variants_anyOf_i0_items_remediate_anyOf_i0) |
| [item 1](#spec_imports_items_variants_anyOf_i0_items_remediate_anyOf_i1) |

###### <a name="spec_imports_items_variants_anyOf_i0_items_remediate_anyOf_i0"></a>4.8.1.8.1.1.4.1. Property `item 0`

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | No      |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                                                       | Description |
| ------------------------------------------------------------------------------------- | ----------- |
| [TransformStep](#spec_imports_items_variants_anyOf_i0_items_remediate_anyOf_i0_items) | -           |

###### <a name="spec_imports_items_variants_anyOf_i0_items_remediate_anyOf_i0_items"></a>4.8.1.8.1.1.4.1.1. TransformStep

|                           |                                                                                                     |
| ------------------------- | --------------------------------------------------------------------------------------------------- |
| **Type**                  | `combining`                                                                                         |
| **Required**              | No                                                                                                  |
| **Additional properties** | Any type allowed                                                                                    |
| **Same definition as**    | [spec_defaults_anyOf_i0_transform_anyOf_i0_items](#spec_defaults_anyOf_i0_transform_anyOf_i0_items) |

###### <a name="spec_imports_items_variants_anyOf_i0_items_remediate_anyOf_i1"></a>4.8.1.8.1.1.4.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

###### <a name="spec_imports_items_variants_anyOf_i1"></a>4.8.1.8.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_imports_items_owners"></a>4.8.1.9. Property `owners`

**Title:** Owners

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Owners as Backstage entity refs (stamped as `io.knock.owners`).

| Any of(Option)                                |
| --------------------------------------------- |
| [item 0](#spec_imports_items_owners_anyOf_i0) |
| [item 1](#spec_imports_items_owners_anyOf_i1) |

###### <a name="spec_imports_items_owners_anyOf_i0"></a>4.8.1.9.1. Property `item 0`

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | No                |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be                           | Description |
| --------------------------------------------------------- | ----------- |
| [item 0 items](#spec_imports_items_owners_anyOf_i0_items) | -           |

###### <a name="spec_imports_items_owners_anyOf_i0_items"></a>4.8.1.9.1.1. item 0 items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_imports_items_owners_anyOf_i1"></a>4.8.1.9.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_imports_items_vendor"></a>4.8.1.10. Property `vendor`

**Title:** Vendor

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Vendor (overrides defaults), stamped as `org.opencontainers.image.vendor`.

| Any of(Option)                                |
| --------------------------------------------- |
| [item 0](#spec_imports_items_vendor_anyOf_i0) |
| [item 1](#spec_imports_items_vendor_anyOf_i1) |

###### <a name="spec_imports_items_vendor_anyOf_i0"></a>4.8.1.10.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="spec_imports_items_vendor_anyOf_i1"></a>4.8.1.10.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_imports_items_probe"></a>4.8.1.11. Property `probe`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Probe (overrides defaults). Run guard for a rebuild: required when the effective transform lists a behavior-altering step (`setUser`, `removePackages`), accepted otherwise, and run after every rebuild. Not part of the transform version: changing it alone plans no rebuild.

| Any of(Option)                               |
| -------------------------------------------- |
| [Probe](#spec_imports_items_probe_anyOf_i0)  |
| [item 1](#spec_imports_items_probe_anyOf_i1) |

###### <a name="spec_imports_items_probe_anyOf_i0"></a>4.8.1.11.1. Property `Probe`

**Title:** Probe

|                           |                                                 |
| ------------------------- | ----------------------------------------------- |
| **Type**                  | `object`                                        |
| **Required**              | No                                              |
| **Additional properties** | Not allowed                                     |
| **Same definition as**    | [Probe](#spec_defaults_anyOf_i0_probe_anyOf_i0) |

**Description:** A command that must exit 0 inside a rebuilt image before knock keeps it.

###### <a name="spec_imports_items_probe_anyOf_i1"></a>4.8.1.11.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_imports_items_template"></a>4.8.1.12. Property `template`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Template of this import; its annotations override the policy's, key by key. An import can change a key of the policy, not remove it. As in a Kubernetes Deployment, describes what the policy creates. Changing it alone places nothing again: an artifact already placed keeps its annotations until its next placement.

| Any of(Option)                                    |
| ------------------------------------------------- |
| [Template](#spec_imports_items_template_anyOf_i0) |
| [item 1](#spec_imports_items_template_anyOf_i1)   |

###### <a name="spec_imports_items_template_anyOf_i0"></a>4.8.1.12.1. Property `Template`

**Title:** Template

|                           |                                     |
| ------------------------- | ----------------------------------- |
| **Type**                  | `object`                            |
| **Required**              | No                                  |
| **Additional properties** | Not allowed                         |
| **Same definition as**    | [Template](#spec_template_anyOf_i0) |

###### <a name="spec_imports_items_template_anyOf_i1"></a>4.8.1.12.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="spec_imports_items_declarations"></a>4.8.1.13. Property `declarations`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Declarations of this import; a field overrides the policy's, analyzer by analyzer and field by field. An import can change a field of the policy, not remove it. knock signs them in a `https://regis.dev/predicate/declarations/v1` attestation on every image it places, and attests again an image already placed when they change. Requires a configured signer, and a registry source.

| Any of(Option)                                            |
| --------------------------------------------------------- |
| [Declarations](#spec_imports_items_declarations_anyOf_i0) |
| [item 1](#spec_imports_items_declarations_anyOf_i1)       |

###### <a name="spec_imports_items_declarations_anyOf_i0"></a>4.8.1.13.1. Property `Declarations`

**Title:** Declarations

|                           |                                             |
| ------------------------- | ------------------------------------------- |
| **Type**                  | `object`                                    |
| **Required**              | No                                          |
| **Additional properties** | Not allowed                                 |
| **Same definition as**    | [Declarations](#spec_declarations_anyOf_i0) |

###### <a name="spec_imports_items_declarations_anyOf_i1"></a>4.8.1.13.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

----------------------------------------------------------------------------------------------------------------------------
