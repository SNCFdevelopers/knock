# Copy attestation predicate (SLSA dependency/v1, draft)

- [1. Property `ingestor`](#ingestor)
  - [1.1. Property `id`](#ingestor_id)
  - [1.2. Property `name`](#ingestor_name)
    - [1.2.1. Property `item 0`](#ingestor_name_anyOf_i0)
    - [1.2.2. Property `item 1`](#ingestor_name_anyOf_i1)
- [2. Property `ingestionPlatform`](#ingestionPlatform)
  - [2.1. Property `id`](#ingestionPlatform_id)
- [3. Property `upstream`](#upstream)
  - [3.1. Property `registry`](#upstream_registry)
  - [3.2. Property `name`](#upstream_name)
  - [3.3. Property `version`](#upstream_version)
  - [3.4. Property `digest`](#upstream_digest)
    - [3.4.1. Property `additionalProperties`](#upstream_digest_additionalProperties)
- [4. Property `ingestion`](#ingestion)
  - [4.1. Property `timestamp`](#ingestion_timestamp)
  - [4.2. Property `path`](#ingestion_path)
- [5. Property `knock`](#knock)
  - [5.1. Property `policy`](#knock_policy)
  - [5.2. Property `import`](#knock_import)
  - [5.3. Property `variant`](#knock_variant)

**Title:** Copy attestation predicate (SLSA dependency/v1, draft)

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

**Description:** SLSA `dependency/v1` (draft), level-1 fields, plus knock's identity of the copy.

| Property                                   | Pattern | Type   | Deprecated | Definition                   | Title/Description |
| ------------------------------------------ | ------- | ------ | ---------- | ---------------------------- | ----------------- |
| + [ingestor](#ingestor )                   | No      | object | No         | In #/$defs/Ingestor          | Ingestor          |
| + [ingestionPlatform](#ingestionPlatform ) | No      | object | No         | In #/$defs/IngestionPlatform | IngestionPlatform |
| + [upstream](#upstream )                   | No      | object | No         | In #/$defs/UpstreamArtifact  | UpstreamArtifact  |
| + [ingestion](#ingestion )                 | No      | object | No         | In #/$defs/Ingestion         | Ingestion         |
| + [knock](#knock )                         | No      | object | No         | In #/$defs/KnockIngestion    | KnockIngestion    |

## <a name="ingestor"></a>1. Property `ingestor`

**Title:** Ingestor

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | Yes              |
| **Additional properties** | Not allowed      |
| **Defined in**            | #/$defs/Ingestor |

**Description:** `dependency/v1` `ingestor`: the knock instance that admitted the artifact.

| Property                  | Pattern | Type        | Deprecated | Definition | Title/Description |
| ------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| + [id](#ingestor_id )     | No      | string      | No         | -          | Id                |
| - [name](#ingestor_name ) | No      | Combination | No         | -          | Name              |

### <a name="ingestor_id"></a>1.1. Property `id`

**Title:** Id

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

### <a name="ingestor_name"></a>1.2. Property `name`

**Title:** Name

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                    |
| --------------------------------- |
| [item 0](#ingestor_name_anyOf_i0) |
| [item 1](#ingestor_name_anyOf_i1) |

#### <a name="ingestor_name_anyOf_i0"></a>1.2.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

#### <a name="ingestor_name_anyOf_i1"></a>1.2.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

## <a name="ingestionPlatform"></a>2. Property `ingestionPlatform`

**Title:** IngestionPlatform

|                           |                           |
| ------------------------- | ------------------------- |
| **Type**                  | `object`                  |
| **Required**              | Yes                       |
| **Additional properties** | Not allowed               |
| **Defined in**            | #/$defs/IngestionPlatform |

**Description:** `dependency/v1` `ingestionPlatform`: the software that admits.

| Property                       | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| + [id](#ingestionPlatform_id ) | No      | string | No         | -          | Id                |

### <a name="ingestionPlatform_id"></a>2.1. Property `id`

**Title:** Id

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

## <a name="upstream"></a>3. Property `upstream`

**Title:** UpstreamArtifact

|                           |                          |
| ------------------------- | ------------------------ |
| **Type**                  | `object`                 |
| **Required**              | Yes                      |
| **Additional properties** | Not allowed              |
| **Defined in**            | #/$defs/UpstreamArtifact |

**Description:** `dependency/v1` `upstream`: the artifact as its upstream registry publishes it.

| Property                          | Pattern | Type   | Deprecated | Definition | Title/Description |
| --------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [registry](#upstream_registry ) | No      | string | No         | -          | Registry          |
| + [name](#upstream_name )         | No      | string | No         | -          | Name              |
| + [version](#upstream_version )   | No      | string | No         | -          | Version           |
| + [digest](#upstream_digest )     | No      | object | No         | -          | Digest            |

### <a name="upstream_registry"></a>3.1. Property `registry`

**Title:** Registry

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

### <a name="upstream_name"></a>3.2. Property `name`

**Title:** Name

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

### <a name="upstream_version"></a>3.3. Property `version`

**Title:** Version

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

### <a name="upstream_digest"></a>3.4. Property `digest`

**Title:** Digest

|                           |                                                                                              |
| ------------------------- | -------------------------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                                     |
| **Required**              | Yes                                                                                          |
| **Additional properties** | [Each additional property must conform to the schema](#upstream_digest_additionalProperties) |

| Property                                     | Pattern | Type   | Deprecated | Definition | Title/Description |
| -------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#upstream_digest_additionalProperties ) | No      | string | No         | -          | -                 |

#### <a name="upstream_digest_additionalProperties"></a>3.4.1. Property `additionalProperties`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

## <a name="ingestion"></a>4. Property `ingestion`

**Title:** Ingestion

|                           |                   |
| ------------------------- | ----------------- |
| **Type**                  | `object`          |
| **Required**              | Yes               |
| **Additional properties** | Not allowed       |
| **Defined in**            | #/$defs/Ingestion |

**Description:** `dependency/v1` `ingestion`: when, and where knock placed it.

| Property                             | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| + [timestamp](#ingestion_timestamp ) | No      | string | No         | -          | Timestamp         |
| + [path](#ingestion_path )           | No      | string | No         | -          | Path              |

### <a name="ingestion_timestamp"></a>4.1. Property `timestamp`

**Title:** Timestamp

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

### <a name="ingestion_path"></a>4.2. Property `path`

**Title:** Path

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

## <a name="knock"></a>5. Property `knock`

**Title:** KnockIngestion

|                           |                        |
| ------------------------- | ---------------------- |
| **Type**                  | `object`               |
| **Required**              | Yes                    |
| **Additional properties** | Not allowed            |
| **Defined in**            | #/$defs/KnockIngestion |

**Description:** knock's own facts on a copy. Consumers of the draft ignore unknown fields.

| Property                     | Pattern | Type   | Deprecated | Definition | Title/Description |
| ---------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [policy](#knock_policy )   | No      | string | No         | -          | Policy            |
| + [import](#knock_import )   | No      | string | No         | -          | Import            |
| + [variant](#knock_variant ) | No      | string | No         | -          | Variant           |

### <a name="knock_policy"></a>5.1. Property `policy`

**Title:** Policy

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

### <a name="knock_import"></a>5.2. Property `import`

**Title:** Import

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

### <a name="knock_variant"></a>5.3. Property `variant`

**Title:** Variant

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

----------------------------------------------------------------------------------------------------------------------------
