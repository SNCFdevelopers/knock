# Rebuild provenance (SLSA Provenance v1, build type transform/v1)

- [1. Property `buildDefinition`](#buildDefinition)
  - [1.1. Property `buildType`](#buildDefinition_buildType)
  - [1.2. Property `externalParameters`](#buildDefinition_externalParameters)
    - [1.2.1. Property `policy`](#buildDefinition_externalParameters_policy)
    - [1.2.2. Property `import`](#buildDefinition_externalParameters_import)
    - [1.2.3. Property `variant`](#buildDefinition_externalParameters_variant)
    - [1.2.4. Property `steps`](#buildDefinition_externalParameters_steps)
      - [1.2.4.1. TransformStepFact](#buildDefinition_externalParameters_steps_items)
        - [1.2.4.1.1. Property `name`](#buildDefinition_externalParameters_steps_items_name)
        - [1.2.4.1.2. Property `params`](#buildDefinition_externalParameters_steps_items_params)
    - [1.2.5. Property `remediation`](#buildDefinition_externalParameters_remediation)
      - [1.2.5.1. Property `RemediationFact`](#buildDefinition_externalParameters_remediation_anyOf_i0)
        - [1.2.5.1.1. Property `steps`](#buildDefinition_externalParameters_remediation_anyOf_i0_steps)
          - [1.2.5.1.1.1. TransformStepFact](#buildDefinition_externalParameters_remediation_anyOf_i0_steps_items)
        - [1.2.5.1.2. Property `epoch`](#buildDefinition_externalParameters_remediation_anyOf_i0_epoch)
        - [1.2.5.1.3. Property `skipped`](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped)
          - [1.2.5.1.3.1. Property `item 0`](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0)
            - [1.2.5.1.3.1.1. SkippedStepFact](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items)
              - [1.2.5.1.3.1.1.1. Property `name`](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items_name)
              - [1.2.5.1.3.1.1.2. Property `reason`](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items_reason)
              - [1.2.5.1.3.1.1.3. Property `sourceUser`](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items_sourceUser)
          - [1.2.5.1.3.2. Property `item 1`](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i1)
      - [1.2.5.2. Property `item 1`](#buildDefinition_externalParameters_remediation_anyOf_i1)
  - [1.3. Property `internalParameters`](#buildDefinition_internalParameters)
    - [1.3.1. Property `transformVersion`](#buildDefinition_internalParameters_transformVersion)
  - [1.4. Property `resolvedDependencies`](#buildDefinition_resolvedDependencies)
    - [1.4.1. ResourceDescriptor](#buildDefinition_resolvedDependencies_items)
      - [1.4.1.1. Property `uri`](#buildDefinition_resolvedDependencies_items_uri)
      - [1.4.1.2. Property `digest`](#buildDefinition_resolvedDependencies_items_digest)
        - [1.4.1.2.1. Property `additionalProperties`](#buildDefinition_resolvedDependencies_items_digest_additionalProperties)
      - [1.4.1.3. Property `name`](#buildDefinition_resolvedDependencies_items_name)
        - [1.4.1.3.1. Property `item 0`](#buildDefinition_resolvedDependencies_items_name_anyOf_i0)
        - [1.4.1.3.2. Property `item 1`](#buildDefinition_resolvedDependencies_items_name_anyOf_i1)
- [2. Property `runDetails`](#runDetails)
  - [2.1. Property `builder`](#runDetails_builder)
    - [2.1.1. Property `id`](#runDetails_builder_id)
  - [2.2. Property `metadata`](#runDetails_metadata)
    - [2.2.1. Property `startedOn`](#runDetails_metadata_startedOn)

**Title:** Rebuild provenance (SLSA Provenance v1, build type transform/v1)

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

**Description:** A SLSA Provenance v1 predicate whose build type is knock's `transform/v1`.

BuildKit's own provenance stays: it says how the layers were built; this one says
why, and from which source.

| Property                               | Pattern | Type   | Deprecated | Definition                          | Title/Description        |
| -------------------------------------- | ------- | ------ | ---------- | ----------------------------------- | ------------------------ |
| + [buildDefinition](#buildDefinition ) | No      | object | No         | In #/$defs/TransformBuildDefinition | TransformBuildDefinition |
| + [runDetails](#runDetails )           | No      | object | No         | In #/$defs/RunDetails               | RunDetails               |

## <a name="buildDefinition"></a>1. Property `buildDefinition`

**Title:** TransformBuildDefinition

|                           |                                  |
| ------------------------- | -------------------------------- |
| **Type**                  | `object`                         |
| **Required**              | Yes                              |
| **Additional properties** | Not allowed                      |
| **Defined in**            | #/$defs/TransformBuildDefinition |

**Description:** SLSA `buildDefinition` of a knock rebuild.

| Property                                                         | Pattern | Type   | Deprecated | Definition                             | Title/Description           |
| ---------------------------------------------------------------- | ------- | ------ | ---------- | -------------------------------------- | --------------------------- |
| + [buildType](#buildDefinition_buildType )                       | No      | string | No         | -                                      | Buildtype                   |
| + [externalParameters](#buildDefinition_externalParameters )     | No      | object | No         | In #/$defs/TransformParameters         | TransformParameters         |
| + [internalParameters](#buildDefinition_internalParameters )     | No      | object | No         | In #/$defs/TransformInternalParameters | TransformInternalParameters |
| + [resolvedDependencies](#buildDefinition_resolvedDependencies ) | No      | array  | No         | -                                      | Resolveddependencies        |

### <a name="buildDefinition_buildType"></a>1.1. Property `buildType`

**Title:** Buildtype

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

### <a name="buildDefinition_externalParameters"></a>1.2. Property `externalParameters`

**Title:** TransformParameters

|                           |                             |
| ------------------------- | --------------------------- |
| **Type**                  | `object`                    |
| **Required**              | Yes                         |
| **Additional properties** | Not allowed                 |
| **Defined in**            | #/$defs/TransformParameters |

**Description:** `externalParameters` of the `transform/v1` build type: what the operator asked for.

`import` uses its public spelling (the same key as `io.knock.import`) via an alias.

| Property                                                          | Pattern | Type        | Deprecated | Definition | Title/Description |
| ----------------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| + [policy](#buildDefinition_externalParameters_policy )           | No      | string      | No         | -          | Policy            |
| + [import](#buildDefinition_externalParameters_import )           | No      | string      | No         | -          | Import            |
| + [variant](#buildDefinition_externalParameters_variant )         | No      | string      | No         | -          | Variant           |
| - [steps](#buildDefinition_externalParameters_steps )             | No      | array       | No         | -          | Steps             |
| - [remediation](#buildDefinition_externalParameters_remediation ) | No      | Combination | No         | -          | -                 |

#### <a name="buildDefinition_externalParameters_policy"></a>1.2.1. Property `policy`

**Title:** Policy

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="buildDefinition_externalParameters_import"></a>1.2.2. Property `import`

**Title:** Import

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="buildDefinition_externalParameters_variant"></a>1.2.3. Property `variant`

**Title:** Variant

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="buildDefinition_externalParameters_steps"></a>1.2.4. Property `steps`

**Title:** Steps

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

| Each item of this array must be                                      | Description                                                                |
| -------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| [TransformStepFact](#buildDefinition_externalParameters_steps_items) | One resolved hardening step as recorded in the provenance (name + params). |

##### <a name="buildDefinition_externalParameters_steps_items"></a>1.2.4.1. TransformStepFact

**Title:** TransformStepFact

|                           |                           |
| ------------------------- | ------------------------- |
| **Type**                  | `object`                  |
| **Required**              | No                        |
| **Additional properties** | Not allowed               |
| **Defined in**            | #/$defs/TransformStepFact |

**Description:** One resolved hardening step as recorded in the provenance (name + params).

| Property                                                            | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [name](#buildDefinition_externalParameters_steps_items_name )     | No      | string | No         | -          | Name              |
| - [params](#buildDefinition_externalParameters_steps_items_params ) | No      | object | No         | -          | Params            |

###### <a name="buildDefinition_externalParameters_steps_items_name"></a>1.2.4.1.1. Property `name`

**Title:** Name

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

###### <a name="buildDefinition_externalParameters_steps_items_params"></a>1.2.4.1.2. Property `params`

**Title:** Params

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Any type allowed |

| Property                                                                           | Pattern | Type   | Deprecated | Definition | Title/Description |
| ---------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#buildDefinition_externalParameters_steps_items_params_additionalProperties ) | No      | object | No         | -          | -                 |

#### <a name="buildDefinition_externalParameters_remediation"></a>1.2.5. Property `remediation`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                                                              |
| --------------------------------------------------------------------------- |
| [RemediationFact](#buildDefinition_externalParameters_remediation_anyOf_i0) |
| [item 1](#buildDefinition_externalParameters_remediation_anyOf_i1)          |

##### <a name="buildDefinition_externalParameters_remediation_anyOf_i0"></a>1.2.5.1. Property `RemediationFact`

**Title:** RemediationFact

|                           |                         |
| ------------------------- | ----------------------- |
| **Type**                  | `object`                |
| **Required**              | No                      |
| **Additional properties** | Not allowed             |
| **Defined in**            | #/$defs/RemediationFact |

**Description:** The remediation applied on the plan's order: its steps and the order's epoch.

| Property                                                                       | Pattern | Type        | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------ | ------- | ----------- | ---------- | ---------- | ----------------- |
| + [steps](#buildDefinition_externalParameters_remediation_anyOf_i0_steps )     | No      | array       | No         | -          | Steps             |
| + [epoch](#buildDefinition_externalParameters_remediation_anyOf_i0_epoch )     | No      | string      | No         | -          | Epoch             |
| - [skipped](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped ) | No      | Combination | No         | -          | Skipped           |

###### <a name="buildDefinition_externalParameters_remediation_anyOf_i0_steps"></a>1.2.5.1.1. Property `steps`

**Title:** Steps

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

| Each item of this array must be                                                           | Description                                                                |
| ----------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| [TransformStepFact](#buildDefinition_externalParameters_remediation_anyOf_i0_steps_items) | One resolved hardening step as recorded in the provenance (name + params). |

###### <a name="buildDefinition_externalParameters_remediation_anyOf_i0_steps_items"></a>1.2.5.1.1.1. TransformStepFact

**Title:** TransformStepFact

|                           |                                                                      |
| ------------------------- | -------------------------------------------------------------------- |
| **Type**                  | `object`                                                             |
| **Required**              | No                                                                   |
| **Additional properties** | Not allowed                                                          |
| **Same definition as**    | [TransformStepFact](#buildDefinition_externalParameters_steps_items) |

**Description:** One resolved hardening step as recorded in the provenance (name + params).

###### <a name="buildDefinition_externalParameters_remediation_anyOf_i0_epoch"></a>1.2.5.1.2. Property `epoch`

**Title:** Epoch

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

###### <a name="buildDefinition_externalParameters_remediation_anyOf_i0_skipped"></a>1.2.5.1.3. Property `skipped`

**Title:** Skipped

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                                                                      |
| ----------------------------------------------------------------------------------- |
| [item 0](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0) |
| [item 1](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i1) |

###### <a name="buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0"></a>1.2.5.1.3.1. Property `item 0`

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

| Each item of this array must be                                                                    | Description                                              |
| -------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| [SkippedStepFact](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items) | A declared remediation step the build left out, and why. |

###### <a name="buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items"></a>1.2.5.1.3.1.1. SkippedStepFact

**Title:** SkippedStepFact

|                           |                         |
| ------------------------- | ----------------------- |
| **Type**                  | `object`                |
| **Required**              | No                      |
| **Additional properties** | Not allowed             |
| **Defined in**            | #/$defs/SkippedStepFact |

**Description:** A declared remediation step the build left out, and why.

| Property                                                                                                    | Pattern | Type   | Deprecated | Definition | Title/Description |
| ----------------------------------------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [name](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items_name )             | No      | string | No         | -          | Name              |
| + [reason](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items_reason )         | No      | string | No         | -          | Reason            |
| + [sourceUser](#buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items_sourceUser ) | No      | string | No         | -          | Sourceuser        |

###### <a name="buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items_name"></a>1.2.5.1.3.1.1.1. Property `name`

**Title:** Name

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

###### <a name="buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items_reason"></a>1.2.5.1.3.1.1.2. Property `reason`

**Title:** Reason

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

###### <a name="buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i0_items_sourceUser"></a>1.2.5.1.3.1.1.3. Property `sourceUser`

**Title:** Sourceuser

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

###### <a name="buildDefinition_externalParameters_remediation_anyOf_i0_skipped_anyOf_i1"></a>1.2.5.1.3.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

##### <a name="buildDefinition_externalParameters_remediation_anyOf_i1"></a>1.2.5.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

### <a name="buildDefinition_internalParameters"></a>1.3. Property `internalParameters`

**Title:** TransformInternalParameters

|                           |                                     |
| ------------------------- | ----------------------------------- |
| **Type**                  | `object`                            |
| **Required**              | Yes                                 |
| **Additional properties** | Not allowed                         |
| **Defined in**            | #/$defs/TransformInternalParameters |

**Description:** `internalParameters` of the `transform/v1` build type: what knock derived.

| Property                                                                    | Pattern | Type   | Deprecated | Definition | Title/Description |
| --------------------------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [transformVersion](#buildDefinition_internalParameters_transformVersion ) | No      | string | No         | -          | Transformversion  |

#### <a name="buildDefinition_internalParameters_transformVersion"></a>1.3.1. Property `transformVersion`

**Title:** Transformversion

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

### <a name="buildDefinition_resolvedDependencies"></a>1.4. Property `resolvedDependencies`

**Title:** Resolveddependencies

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

| Each item of this array must be                                   | Description                                              |
| ----------------------------------------------------------------- | -------------------------------------------------------- |
| [ResourceDescriptor](#buildDefinition_resolvedDependencies_items) | An in-toto ResourceDescriptor, as far as knock fills it. |

#### <a name="buildDefinition_resolvedDependencies_items"></a>1.4.1. ResourceDescriptor

**Title:** ResourceDescriptor

|                           |                            |
| ------------------------- | -------------------------- |
| **Type**                  | `object`                   |
| **Required**              | No                         |
| **Additional properties** | Not allowed                |
| **Defined in**            | #/$defs/ResourceDescriptor |

**Description:** An in-toto ResourceDescriptor, as far as knock fills it.

| Property                                                        | Pattern | Type        | Deprecated | Definition | Title/Description |
| --------------------------------------------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| + [uri](#buildDefinition_resolvedDependencies_items_uri )       | No      | string      | No         | -          | Uri               |
| + [digest](#buildDefinition_resolvedDependencies_items_digest ) | No      | object      | No         | -          | Digest            |
| - [name](#buildDefinition_resolvedDependencies_items_name )     | No      | Combination | No         | -          | Name              |

##### <a name="buildDefinition_resolvedDependencies_items_uri"></a>1.4.1.1. Property `uri`

**Title:** Uri

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

##### <a name="buildDefinition_resolvedDependencies_items_digest"></a>1.4.1.2. Property `digest`

**Title:** Digest

|                           |                                                                                                                                |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **Type**                  | `object`                                                                                                                       |
| **Required**              | Yes                                                                                                                            |
| **Additional properties** | [Each additional property must conform to the schema](#buildDefinition_resolvedDependencies_items_digest_additionalProperties) |

| Property                                                                       | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#buildDefinition_resolvedDependencies_items_digest_additionalProperties ) | No      | string | No         | -          | -                 |

###### <a name="buildDefinition_resolvedDependencies_items_digest_additionalProperties"></a>1.4.1.2.1. Property `additionalProperties`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

##### <a name="buildDefinition_resolvedDependencies_items_name"></a>1.4.1.3. Property `name`

**Title:** Name

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                                                      |
| ------------------------------------------------------------------- |
| [item 0](#buildDefinition_resolvedDependencies_items_name_anyOf_i0) |
| [item 1](#buildDefinition_resolvedDependencies_items_name_anyOf_i1) |

###### <a name="buildDefinition_resolvedDependencies_items_name_anyOf_i0"></a>1.4.1.3.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

###### <a name="buildDefinition_resolvedDependencies_items_name_anyOf_i1"></a>1.4.1.3.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

## <a name="runDetails"></a>2. Property `runDetails`

**Title:** RunDetails

|                           |                    |
| ------------------------- | ------------------ |
| **Type**                  | `object`           |
| **Required**              | Yes                |
| **Additional properties** | Not allowed        |
| **Defined in**            | #/$defs/RunDetails |

**Description:** SLSA `runDetails` of a knock rebuild.

| Property                            | Pattern | Type   | Deprecated | Definition               | Title/Description |
| ----------------------------------- | ------- | ------ | ---------- | ------------------------ | ----------------- |
| + [builder](#runDetails_builder )   | No      | object | No         | In #/$defs/Builder       | Builder           |
| + [metadata](#runDetails_metadata ) | No      | object | No         | In #/$defs/BuildMetadata | BuildMetadata     |

### <a name="runDetails_builder"></a>2.1. Property `builder`

**Title:** Builder

|                           |                 |
| ------------------------- | --------------- |
| **Type**                  | `object`        |
| **Required**              | Yes             |
| **Additional properties** | Not allowed     |
| **Defined in**            | #/$defs/Builder |

**Description:** SLSA `runDetails.builder`.

| Property                        | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [id](#runDetails_builder_id ) | No      | string | No         | -          | Id                |

#### <a name="runDetails_builder_id"></a>2.1.1. Property `id`

**Title:** Id

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

### <a name="runDetails_metadata"></a>2.2. Property `metadata`

**Title:** BuildMetadata

|                           |                       |
| ------------------------- | --------------------- |
| **Type**                  | `object`              |
| **Required**              | Yes                   |
| **Additional properties** | Not allowed           |
| **Defined in**            | #/$defs/BuildMetadata |

**Description:** SLSA `runDetails.metadata`, as far as knock fills it.

| Property                                       | Pattern | Type   | Deprecated | Definition | Title/Description |
| ---------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [startedOn](#runDetails_metadata_startedOn ) | No      | string | No         | -          | Startedon         |

#### <a name="runDetails_metadata_startedOn"></a>2.2.1. Property `startedOn`

**Title:** Startedon

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

----------------------------------------------------------------------------------------------------------------------------
