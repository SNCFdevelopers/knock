# CoverageReport (knock audit JSON output)

- [1. Property `apiVersion`](#apiVersion)
- [2. Property `kind`](#kind)
- [3. Property `registries`](#registries)
  - [3.1. registries items](#registries_items)
- [4. Property `counts`](#counts)
  - [4.1. Property `scanned`](#counts_scanned)
  - [4.2. Property `covered`](#counts_covered)
  - [4.3. Property `uncovered`](#counts_uncovered)
  - [4.4. Property `admitted_in_place`](#counts_admitted_in_place)
  - [4.5. Property `signed`](#counts_signed)
  - [4.6. Property `unsigned`](#counts_unsigned)
  - [4.7. Property `with_sbom`](#counts_with_sbom)
  - [4.8. Property `without_sbom`](#counts_without_sbom)
  - [4.9. Property `errored`](#counts_errored)
  - [4.10. Property `repositories`](#counts_repositories)
  - [4.11. Property `repositories_without_images`](#counts_repositories_without_images)
  - [4.12. Property `repositories_errored`](#counts_repositories_errored)
- [5. Property `outcomes`](#outcomes)
  - [5.1. CoverageOutcome](#outcomes_items)
    - [5.1.1. Property `image_ref`](#outcomes_items_image_ref)
    - [5.1.2. Property `digest`](#outcomes_items_digest)
      - [5.1.2.1. Property `item 0`](#outcomes_items_digest_anyOf_i0)
      - [5.1.2.2. Property `item 1`](#outcomes_items_digest_anyOf_i1)
    - [5.1.3. Property `covered`](#outcomes_items_covered)
    - [5.1.4. Property `signed`](#outcomes_items_signed)
      - [5.1.4.1. Property `item 0`](#outcomes_items_signed_anyOf_i0)
      - [5.1.4.2. Property `item 1`](#outcomes_items_signed_anyOf_i1)
    - [5.1.5. Property `sbom`](#outcomes_items_sbom)
      - [5.1.5.1. Property `item 0`](#outcomes_items_sbom_anyOf_i0)
      - [5.1.5.2. Property `item 1`](#outcomes_items_sbom_anyOf_i1)
    - [5.1.6. Property `sbom_formats`](#outcomes_items_sbom_formats)
      - [5.1.6.1. Property `item 0`](#outcomes_items_sbom_formats_anyOf_i0)
        - [5.1.6.1.1. item 0 items](#outcomes_items_sbom_formats_anyOf_i0_items)
      - [5.1.6.2. Property `item 1`](#outcomes_items_sbom_formats_anyOf_i1)
    - [5.1.7. Property `policy`](#outcomes_items_policy)
      - [5.1.7.1. Property `item 0`](#outcomes_items_policy_anyOf_i0)
      - [5.1.7.2. Property `item 1`](#outcomes_items_policy_anyOf_i1)
    - [5.1.8. Property `admitted_in_place`](#outcomes_items_admitted_in_place)
      - [5.1.8.1. Property `item 0`](#outcomes_items_admitted_in_place_anyOf_i0)
      - [5.1.8.2. Property `item 1`](#outcomes_items_admitted_in_place_anyOf_i1)
    - [5.1.9. Property `error`](#outcomes_items_error)
      - [5.1.9.1. Property `ErrorInfo`](#outcomes_items_error_anyOf_i0)
        - [5.1.9.1.1. Property `type`](#outcomes_items_error_anyOf_i0_type)
        - [5.1.9.1.2. Property `message`](#outcomes_items_error_anyOf_i0_message)
        - [5.1.9.1.3. Property `exit_code`](#outcomes_items_error_anyOf_i0_exit_code)
      - [5.1.9.2. Property `item 1`](#outcomes_items_error_anyOf_i1)
- [6. Property `repository_errors`](#repository_errors)
  - [6.1. RepositoryError](#repository_errors_items)
    - [6.1.1. Property `repository`](#repository_errors_items_repository)
    - [6.1.2. Property `error`](#repository_errors_items_error)
- [7. Property `shard`](#shard)
  - [7.1. Property `AuditShard`](#shard_anyOf_i0)
    - [7.1.1. Property `index`](#shard_anyOf_i0_index)
    - [7.1.2. Property `count`](#shard_anyOf_i0_count)
  - [7.2. Property `item 1`](#shard_anyOf_i1)
- [8. Property `perimeter`](#perimeter)
  - [8.1. Property `AuditPerimeter`](#perimeter_anyOf_i0)
    - [8.1.1. Property `repositories`](#perimeter_anyOf_i0_repositories)
      - [8.1.1.1. Property `item 0`](#perimeter_anyOf_i0_repositories_anyOf_i0)
        - [8.1.1.1.1. item 0 items](#perimeter_anyOf_i0_repositories_anyOf_i0_items)
      - [8.1.1.2. Property `item 1`](#perimeter_anyOf_i0_repositories_anyOf_i1)
    - [8.1.2. Property `repository_prefix`](#perimeter_anyOf_i0_repository_prefix)
      - [8.1.2.1. Property `item 0`](#perimeter_anyOf_i0_repository_prefix_anyOf_i0)
      - [8.1.2.2. Property `item 1`](#perimeter_anyOf_i0_repository_prefix_anyOf_i1)
  - [8.2. Property `item 1`](#perimeter_anyOf_i1)

**Title:** CoverageReport (knock audit JSON output)

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Any type allowed |

**Description:** The `knock audit` JSON report. Compatibility rule: within one `apiVersion`, only optional
fields are added; removing, renaming, retyping or changing the meaning of a field bumps it.

| Property                                   | Pattern | Type            | Deprecated | Definition                | Title/Description                                                                  |
| ------------------------------------------ | ------- | --------------- | ---------- | ------------------------- | ---------------------------------------------------------------------------------- |
| - [apiVersion](#apiVersion )               | No      | const           | No         | -                         | Apiversion                                                                         |
| - [kind](#kind )                           | No      | const           | No         | -                         | Kind                                                                               |
| + [registries](#registries )               | No      | array of string | No         | -                         | Registries                                                                         |
| + [counts](#counts )                       | No      | object          | No         | In #/$defs/CoverageCounts | CoverageCounts                                                                     |
| + [outcomes](#outcomes )                   | No      | array           | No         | -                         | Outcomes                                                                           |
| - [repository_errors](#repository_errors ) | No      | array           | No         | -                         | Repository Errors                                                                  |
| - [shard](#shard )                         | No      | Combination     | No         | -                         | Which part of the registry this report covers. Null for all.                       |
| - [perimeter](#perimeter )                 | No      | Combination     | No         | -                         | The repositories the audit was bounded to. Null when it walked the whole registry. |

## <a name="apiVersion"></a>1. Property `apiVersion`

**Title:** Apiversion

|              |                       |
| ------------ | --------------------- |
| **Type**     | `const`               |
| **Required** | No                    |
| **Default**  | `"knock.io/v1alpha1"` |

Specific value: `"knock.io/v1alpha1"`

## <a name="kind"></a>2. Property `kind`

**Title:** Kind

|              |                    |
| ------------ | ------------------ |
| **Type**     | `const`            |
| **Required** | No                 |
| **Default**  | `"CoverageReport"` |

Specific value: `"CoverageReport"`

## <a name="registries"></a>3. Property `registries`

**Title:** Registries

|              |                   |
| ------------ | ----------------- |
| **Type**     | `array of string` |
| **Required** | Yes               |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be       | Description |
| ------------------------------------- | ----------- |
| [registries items](#registries_items) | -           |

### <a name="registries_items"></a>3.1. registries items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

## <a name="counts"></a>4. Property `counts`

**Title:** CoverageCounts

|                           |                        |
| ------------------------- | ---------------------- |
| **Type**                  | `object`               |
| **Required**              | Yes                    |
| **Additional properties** | Any type allowed       |
| **Defined in**            | #/$defs/CoverageCounts |

| Property                                                              | Pattern | Type    | Deprecated | Definition | Title/Description           |
| --------------------------------------------------------------------- | ------- | ------- | ---------- | ---------- | --------------------------- |
| - [scanned](#counts_scanned )                                         | No      | integer | No         | -          | Scanned                     |
| - [covered](#counts_covered )                                         | No      | integer | No         | -          | Covered                     |
| - [uncovered](#counts_uncovered )                                     | No      | integer | No         | -          | Uncovered                   |
| - [admitted_in_place](#counts_admitted_in_place )                     | No      | integer | No         | -          | Admitted In Place           |
| - [signed](#counts_signed )                                           | No      | integer | No         | -          | Signed                      |
| - [unsigned](#counts_unsigned )                                       | No      | integer | No         | -          | Unsigned                    |
| - [with_sbom](#counts_with_sbom )                                     | No      | integer | No         | -          | With Sbom                   |
| - [without_sbom](#counts_without_sbom )                               | No      | integer | No         | -          | Without Sbom                |
| - [errored](#counts_errored )                                         | No      | integer | No         | -          | Errored                     |
| - [repositories](#counts_repositories )                               | No      | integer | No         | -          | Repositories                |
| - [repositories_without_images](#counts_repositories_without_images ) | No      | integer | No         | -          | Repositories Without Images |
| - [repositories_errored](#counts_repositories_errored )               | No      | integer | No         | -          | Repositories Errored        |

### <a name="counts_scanned"></a>4.1. Property `scanned`

**Title:** Scanned

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

### <a name="counts_covered"></a>4.2. Property `covered`

**Title:** Covered

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

### <a name="counts_uncovered"></a>4.3. Property `uncovered`

**Title:** Uncovered

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

**Description:** Images without the stamp, those of `admitted_in_place` included.

### <a name="counts_admitted_in_place"></a>4.4. Property `admitted_in_place`

**Title:** Admitted In Place

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

**Description:** Uncovered images that knock admitted in place. 0 unless `--in-place`. `--fail-on-uncovered` does not count them as gaps.

### <a name="counts_signed"></a>4.5. Property `signed`

**Title:** Signed

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

### <a name="counts_unsigned"></a>4.6. Property `unsigned`

**Title:** Unsigned

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

### <a name="counts_with_sbom"></a>4.7. Property `with_sbom`

**Title:** With Sbom

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

### <a name="counts_without_sbom"></a>4.8. Property `without_sbom`

**Title:** Without Sbom

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

### <a name="counts_errored"></a>4.9. Property `errored`

**Title:** Errored

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

### <a name="counts_repositories"></a>4.10. Property `repositories`

**Title:** Repositories

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

**Description:** Repositories read by this audit, those whose tags could not be listed included.

### <a name="counts_repositories_without_images"></a>4.11. Property `repositories_without_images`

**Title:** Repositories Without Images

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

**Description:** Repositories listed without error that yielded no image: no tags, unknown to the registry, or only referrers fallback tags. Alone it does not affect the exit code: only an unsharded --fail-on gate fails when no repository has an image.

### <a name="counts_repositories_errored"></a>4.12. Property `repositories_errored`

**Title:** Repositories Errored

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | No        |
| **Default**  | `0`       |

## <a name="outcomes"></a>5. Property `outcomes`

**Title:** Outcomes

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | Yes     |

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be    | Description |
| ---------------------------------- | ----------- |
| [CoverageOutcome](#outcomes_items) | -           |

### <a name="outcomes_items"></a>5.1. CoverageOutcome

**Title:** CoverageOutcome

|                           |                         |
| ------------------------- | ----------------------- |
| **Type**                  | `object`                |
| **Required**              | No                      |
| **Additional properties** | Any type allowed        |
| **Defined in**            | #/$defs/CoverageOutcome |

| Property                                                  | Pattern | Type        | Deprecated | Definition | Title/Description                                           |
| --------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ----------------------------------------------------------- |
| + [image_ref](#outcomes_items_image_ref )                 | No      | string      | No         | -          | Image Ref                                                   |
| - [digest](#outcomes_items_digest )                       | No      | Combination | No         | -          | Digest                                                      |
| - [covered](#outcomes_items_covered )                     | No      | boolean     | No         | -          | Covered                                                     |
| - [signed](#outcomes_items_signed )                       | No      | Combination | No         | -          | Signed                                                      |
| - [sbom](#outcomes_items_sbom )                           | No      | Combination | No         | -          | Sbom                                                        |
| - [sbom_formats](#outcomes_items_sbom_formats )           | No      | Combination | No         | -          | Sbom Formats                                                |
| - [policy](#outcomes_items_policy )                       | No      | Combination | No         | -          | Policy                                                      |
| - [admitted_in_place](#outcomes_items_admitted_in_place ) | No      | Combination | No         | -          | Admitted In Place                                           |
| - [error](#outcomes_items_error )                         | No      | Combination | No         | -          | Set when reading this image failed; the probes did not run. |

#### <a name="outcomes_items_image_ref"></a>5.1.1. Property `image_ref`

**Title:** Image Ref

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** The image walked, as `<registry>/<repository>:<tag>`.

#### <a name="outcomes_items_digest"></a>5.1.2. Property `digest`

**Title:** Digest

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Manifest digest — the stable join key. Null when reading the image failed.

| Any of(Option)                            |
| ----------------------------------------- |
| [item 0](#outcomes_items_digest_anyOf_i0) |
| [item 1](#outcomes_items_digest_anyOf_i1) |

##### <a name="outcomes_items_digest_anyOf_i0"></a>5.1.2.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

##### <a name="outcomes_items_digest_anyOf_i1"></a>5.1.2.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="outcomes_items_covered"></a>5.1.3. Property `covered`

**Title:** Covered

|              |           |
| ------------ | --------- |
| **Type**     | `boolean` |
| **Required** | No        |
| **Default**  | `false`   |

**Description:** The image carries knock's provenance stamp.

#### <a name="outcomes_items_signed"></a>5.1.4. Property `signed`

**Title:** Signed

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** A signed attestation referrer was found. Null unless `--signed` and covered.

| Any of(Option)                            |
| ----------------------------------------- |
| [item 0](#outcomes_items_signed_anyOf_i0) |
| [item 1](#outcomes_items_signed_anyOf_i1) |

##### <a name="outcomes_items_signed_anyOf_i0"></a>5.1.4.1. Property `item 0`

|              |           |
| ------------ | --------- |
| **Type**     | `boolean` |
| **Required** | No        |

##### <a name="outcomes_items_signed_anyOf_i1"></a>5.1.4.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="outcomes_items_sbom"></a>5.1.5. Property `sbom`

**Title:** Sbom

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** An SBOM referrer was found. Null unless `--sbom` and covered.

| Any of(Option)                          |
| --------------------------------------- |
| [item 0](#outcomes_items_sbom_anyOf_i0) |
| [item 1](#outcomes_items_sbom_anyOf_i1) |

##### <a name="outcomes_items_sbom_anyOf_i0"></a>5.1.5.1. Property `item 0`

|              |           |
| ------------ | --------- |
| **Type**     | `boolean` |
| **Required** | No        |

##### <a name="outcomes_items_sbom_anyOf_i1"></a>5.1.5.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="outcomes_items_sbom_formats"></a>5.1.6. Property `sbom_formats`

**Title:** Sbom Formats

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Sorted SBOM formats (`cyclonedx-json`, `spdx-json`) whose referrer was found; empty when none. Null unless `--sbom` and covered. `sbom` is true exactly when non-empty.

| Any of(Option)                                  |
| ----------------------------------------------- |
| [item 0](#outcomes_items_sbom_formats_anyOf_i0) |
| [item 1](#outcomes_items_sbom_formats_anyOf_i1) |

##### <a name="outcomes_items_sbom_formats_anyOf_i0"></a>5.1.6.1. Property `item 0`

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

| Each item of this array must be                             | Description |
| ----------------------------------------------------------- | ----------- |
| [item 0 items](#outcomes_items_sbom_formats_anyOf_i0_items) | -           |

###### <a name="outcomes_items_sbom_formats_anyOf_i0_items"></a>5.1.6.1.1. item 0 items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

##### <a name="outcomes_items_sbom_formats_anyOf_i1"></a>5.1.6.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="outcomes_items_policy"></a>5.1.7. Property `policy`

**Title:** Policy

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** The stamped `{prefix}.policy`, when covered and the label prefix is set.

| Any of(Option)                            |
| ----------------------------------------- |
| [item 0](#outcomes_items_policy_anyOf_i0) |
| [item 1](#outcomes_items_policy_anyOf_i1) |

##### <a name="outcomes_items_policy_anyOf_i0"></a>5.1.7.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

##### <a name="outcomes_items_policy_anyOf_i1"></a>5.1.7.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="outcomes_items_admitted_in_place"></a>5.1.8. Property `admitted_in_place`

**Title:** Admitted In Place

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** knock admitted the image where it was, without placing it (`knock admit`): its signature and the statement that says so both verify. Null unless `--in-place` and not covered.

| Any of(Option)                                       |
| ---------------------------------------------------- |
| [item 0](#outcomes_items_admitted_in_place_anyOf_i0) |
| [item 1](#outcomes_items_admitted_in_place_anyOf_i1) |

##### <a name="outcomes_items_admitted_in_place_anyOf_i0"></a>5.1.8.1. Property `item 0`

|              |           |
| ------------ | --------- |
| **Type**     | `boolean` |
| **Required** | No        |

##### <a name="outcomes_items_admitted_in_place_anyOf_i1"></a>5.1.8.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="outcomes_items_error"></a>5.1.9. Property `error`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Set when reading this image failed; the probes did not run.

| Any of(Option)                              |
| ------------------------------------------- |
| [ErrorInfo](#outcomes_items_error_anyOf_i0) |
| [item 1](#outcomes_items_error_anyOf_i1)    |

##### <a name="outcomes_items_error_anyOf_i0"></a>5.1.9.1. Property `ErrorInfo`

**Title:** ErrorInfo

|                           |                   |
| ------------------------- | ----------------- |
| **Type**                  | `object`          |
| **Required**              | No                |
| **Additional properties** | Any type allowed  |
| **Defined in**            | #/$defs/ErrorInfo |

| Property                                                 | Pattern | Type    | Deprecated | Definition | Title/Description |
| -------------------------------------------------------- | ------- | ------- | ---------- | ---------- | ----------------- |
| + [type](#outcomes_items_error_anyOf_i0_type )           | No      | string  | No         | -          | Type              |
| + [message](#outcomes_items_error_anyOf_i0_message )     | No      | string  | No         | -          | Message           |
| + [exit_code](#outcomes_items_error_anyOf_i0_exit_code ) | No      | integer | No         | -          | Exit Code         |

###### <a name="outcomes_items_error_anyOf_i0_type"></a>5.1.9.1.1. Property `type`

**Title:** Type

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

###### <a name="outcomes_items_error_anyOf_i0_message"></a>5.1.9.1.2. Property `message`

**Title:** Message

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

###### <a name="outcomes_items_error_anyOf_i0_exit_code"></a>5.1.9.1.3. Property `exit_code`

**Title:** Exit Code

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | Yes       |

##### <a name="outcomes_items_error_anyOf_i1"></a>5.1.9.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

## <a name="repository_errors"></a>6. Property `repository_errors`

**Title:** Repository Errors

|              |         |
| ------------ | ------- |
| **Type**     | `array` |
| **Required** | No      |

**Description:** Repositories whose tags could not be listed. Non-empty fails the audit.

|                      | Array restrictions |
| -------------------- | ------------------ |
| **Min items**        | N/A                |
| **Max items**        | N/A                |
| **Items unicity**    | False              |
| **Additional items** | False              |
| **Tuple validation** | See below          |

| Each item of this array must be             | Description                                                                        |
| ------------------------------------------- | ---------------------------------------------------------------------------------- |
| [RepositoryError](#repository_errors_items) | A repository whose tags could not be listed: none of its images are in 'outcomes'. |

### <a name="repository_errors_items"></a>6.1. RepositoryError

**Title:** RepositoryError

|                           |                         |
| ------------------------- | ----------------------- |
| **Type**                  | `object`                |
| **Required**              | No                      |
| **Additional properties** | Any type allowed        |
| **Defined in**            | #/$defs/RepositoryError |

**Description:** A repository whose tags could not be listed: none of its images are in `outcomes`.

| Property                                             | Pattern | Type   | Deprecated | Definition                                           | Title/Description |
| ---------------------------------------------------- | ------- | ------ | ---------- | ---------------------------------------------------- | ----------------- |
| + [repository](#repository_errors_items_repository ) | No      | string | No         | -                                                    | Repository        |
| + [error](#repository_errors_items_error )           | No      | object | No         | Same as [ErrorInfo](#outcomes_items_error_anyOf_i0 ) | ErrorInfo         |

#### <a name="repository_errors_items_repository"></a>6.1.1. Property `repository`

**Title:** Repository

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** The repository, as `<registry>/<repository>`.

#### <a name="repository_errors_items_error"></a>6.1.2. Property `error`

**Title:** ErrorInfo

|                           |                                             |
| ------------------------- | ------------------------------------------- |
| **Type**                  | `object`                                    |
| **Required**              | Yes                                         |
| **Additional properties** | Any type allowed                            |
| **Same definition as**    | [ErrorInfo](#outcomes_items_error_anyOf_i0) |

## <a name="shard"></a>7. Property `shard`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Which part of the registry this report covers. Null for all.

| Any of(Option)                |
| ----------------------------- |
| [AuditShard](#shard_anyOf_i0) |
| [item 1](#shard_anyOf_i1)     |

### <a name="shard_anyOf_i0"></a>7.1. Property `AuditShard`

**Title:** AuditShard

|                           |                    |
| ------------------------- | ------------------ |
| **Type**                  | `object`           |
| **Required**              | No                 |
| **Additional properties** | Any type allowed   |
| **Defined in**            | #/$defs/AuditShard |

| Property                          | Pattern | Type    | Deprecated | Definition | Title/Description |
| --------------------------------- | ------- | ------- | ---------- | ---------- | ----------------- |
| + [index](#shard_anyOf_i0_index ) | No      | integer | No         | -          | Index             |
| + [count](#shard_anyOf_i0_count ) | No      | integer | No         | -          | Count             |

#### <a name="shard_anyOf_i0_index"></a>7.1.1. Property `index`

**Title:** Index

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | Yes       |

**Description:** 0-based index of this shard.

#### <a name="shard_anyOf_i0_count"></a>7.1.2. Property `count`

**Title:** Count

|              |           |
| ------------ | --------- |
| **Type**     | `integer` |
| **Required** | Yes       |

**Description:** Number of shards the audit was split into.

### <a name="shard_anyOf_i1"></a>7.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

## <a name="perimeter"></a>8. Property `perimeter`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** The repositories the audit was bounded to. Null when it walked the whole registry.

| Any of(Option)                        |
| ------------------------------------- |
| [AuditPerimeter](#perimeter_anyOf_i0) |
| [item 1](#perimeter_anyOf_i1)         |

### <a name="perimeter_anyOf_i0"></a>8.1. Property `AuditPerimeter`

**Title:** AuditPerimeter

|                           |                        |
| ------------------------- | ---------------------- |
| **Type**                  | `object`               |
| **Required**              | No                     |
| **Additional properties** | Any type allowed       |
| **Defined in**            | #/$defs/AuditPerimeter |

**Description:** The part of the registry the caller asked to audit.

| Property                                                      | Pattern | Type        | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| - [repositories](#perimeter_anyOf_i0_repositories )           | No      | Combination | No         | -          | Repositories      |
| - [repository_prefix](#perimeter_anyOf_i0_repository_prefix ) | No      | Combination | No         | -          | Repository Prefix |

#### <a name="perimeter_anyOf_i0_repositories"></a>8.1.1. Property `repositories`

**Title:** Repositories

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** The repositories named with `--repository`, without the registry host. The catalog was not read.

| Any of(Option)                                      |
| --------------------------------------------------- |
| [item 0](#perimeter_anyOf_i0_repositories_anyOf_i0) |
| [item 1](#perimeter_anyOf_i0_repositories_anyOf_i1) |

##### <a name="perimeter_anyOf_i0_repositories_anyOf_i0"></a>8.1.1.1. Property `item 0`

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

| Each item of this array must be                                 | Description |
| --------------------------------------------------------------- | ----------- |
| [item 0 items](#perimeter_anyOf_i0_repositories_anyOf_i0_items) | -           |

###### <a name="perimeter_anyOf_i0_repositories_anyOf_i0_items"></a>8.1.1.1.1. item 0 items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

##### <a name="perimeter_anyOf_i0_repositories_anyOf_i1"></a>8.1.1.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="perimeter_anyOf_i0_repository_prefix"></a>8.1.2. Property `repository_prefix`

**Title:** Repository Prefix

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** The `--repository-prefix`, without its trailing slash: only the repositories of that namespace were audited.

| Any of(Option)                                           |
| -------------------------------------------------------- |
| [item 0](#perimeter_anyOf_i0_repository_prefix_anyOf_i0) |
| [item 1](#perimeter_anyOf_i0_repository_prefix_anyOf_i1) |

##### <a name="perimeter_anyOf_i0_repository_prefix_anyOf_i0"></a>8.1.2.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

##### <a name="perimeter_anyOf_i0_repository_prefix_anyOf_i1"></a>8.1.2.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

### <a name="perimeter_anyOf_i1"></a>8.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

----------------------------------------------------------------------------------------------------------------------------
