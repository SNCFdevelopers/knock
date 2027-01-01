# Verdict (SLSA Verification Summary Attestation v1, as knock writes it)

- [1. Property `verifier`](#verifier)
  - [1.1. Property `id`](#verifier_id)
  - [1.2. Property `version`](#verifier_version)
    - [1.2.1. Property `additionalProperties`](#verifier_version_additionalProperties)
- [2. Property `timeVerified`](#timeVerified)
- [3. Property `timestamp`](#timestamp)
- [4. Property `resourceUri`](#resourceUri)
- [5. Property `policy`](#policy)
  - [5.1. Property `uri`](#policy_uri)
    - [5.1.1. Property `item 0`](#policy_uri_anyOf_i0)
    - [5.1.2. Property `item 1`](#policy_uri_anyOf_i1)
  - [5.2. Property `digest`](#policy_digest)
    - [5.2.1. Property `item 0`](#policy_digest_anyOf_i0)
      - [5.2.1.1. Property `additionalProperties`](#policy_digest_anyOf_i0_additionalProperties)
    - [5.2.2. Property `item 1`](#policy_digest_anyOf_i1)
  - [5.3. Property `name`](#policy_name)
    - [5.3.1. Property `item 0`](#policy_name_anyOf_i0)
    - [5.3.2. Property `item 1`](#policy_name_anyOf_i1)
- [6. Property `inputAttestations`](#inputAttestations)
  - [6.1. VerdictDescriptor](#inputAttestations_items)
- [7. Property `verificationResult`](#verificationResult)
- [8. Property `verifiedLevels`](#verifiedLevels)
  - [8.1. verifiedLevels items](#verifiedLevels_items)

**Title:** Verdict (SLSA Verification Summary Attestation v1, as knock writes it)

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

**Description:** SLSA VSA v1, as knock writes it.

| Property                                     | Pattern | Type             | Deprecated | Definition                   | Title/Description  |
| -------------------------------------------- | ------- | ---------------- | ---------- | ---------------------------- | ------------------ |
| + [verifier](#verifier )                     | No      | object           | No         | In #/$defs/Verifier          | Verifier           |
| + [timeVerified](#timeVerified )             | No      | string           | No         | -                            | Timeverified       |
| + [timestamp](#timestamp )                   | No      | string           | No         | -                            | Timestamp          |
| + [resourceUri](#resourceUri )               | No      | string           | No         | -                            | Resourceuri        |
| + [policy](#policy )                         | No      | object           | No         | In #/$defs/VerdictDescriptor | VerdictDescriptor  |
| - [inputAttestations](#inputAttestations )   | No      | array            | No         | -                            | Inputattestations  |
| + [verificationResult](#verificationResult ) | No      | enum (of string) | No         | -                            | Verificationresult |
| - [verifiedLevels](#verifiedLevels )         | No      | array of string  | No         | -                            | Verifiedlevels     |

## <a name="verifier"></a>1. Property `verifier`

**Title:** Verifier

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | Yes              |
| **Additional properties** | Not allowed      |
| **Defined in**            | #/$defs/Verifier |

| Property                        | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [id](#verifier_id )           | No      | string | No         | -          | Id                |
| - [version](#verifier_version ) | No      | object | No         | -          | Version           |

### <a name="verifier_id"></a>1.1. Property `id`

**Title:** Id

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Who verified: the admission identity (KNOCK_ATTEST_BUILDER_ID).

### <a name="verifier_version"></a>1.2. Property `version`

**Title:** Version

|                           |                                                                                               |
| ------------------------- | --------------------------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                                      |
| **Required**              | No                                                                                            |
| **Additional properties** | [Each additional property must conform to the schema](#verifier_version_additionalProperties) |

**Description:** Tool -> version of what the verdict rests on (regis and its analyzers).

| Property                                      | Pattern | Type   | Deprecated | Definition | Title/Description |
| --------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#verifier_version_additionalProperties ) | No      | string | No         | -          | -                 |

#### <a name="verifier_version_additionalProperties"></a>1.2.1. Property `additionalProperties`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

## <a name="timeVerified"></a>2. Property `timeVerified`

**Title:** Timeverified

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** When the artifact was analyzed: the age of the findings, which judging them again does not change. The verdict has no expiry field: a reader refuses one older than it tolerates (knock verify --max-age).

## <a name="timestamp"></a>3. Property `timestamp`

**Title:** Timestamp

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** When knock signed this verdict. Not a SLSA field: it orders the verdicts of one digest, and the last one signed wins. Kyverno reads it by this name.

## <a name="resourceUri"></a>4. Property `resourceUri`

**Title:** Resourceuri

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

## <a name="policy"></a>5. Property `policy`

**Title:** VerdictDescriptor

|                           |                           |
| ------------------------- | ------------------------- |
| **Type**                  | `object`                  |
| **Required**              | Yes                       |
| **Additional properties** | Not allowed               |
| **Defined in**            | #/$defs/VerdictDescriptor |

**Description:** An in-toto ResourceDescriptor: at least one of `uri` and `digest`.

| Property                    | Pattern | Type        | Deprecated | Definition | Title/Description |
| --------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| - [uri](#policy_uri )       | No      | Combination | No         | -          | Uri               |
| - [digest](#policy_digest ) | No      | Combination | No         | -          | Digest            |
| - [name](#policy_name )     | No      | Combination | No         | -          | Name              |

### <a name="policy_uri"></a>5.1. Property `uri`

**Title:** Uri

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                 |
| ------------------------------ |
| [item 0](#policy_uri_anyOf_i0) |
| [item 1](#policy_uri_anyOf_i1) |

#### <a name="policy_uri_anyOf_i0"></a>5.1.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

#### <a name="policy_uri_anyOf_i1"></a>5.1.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

### <a name="policy_digest"></a>5.2. Property `digest`

**Title:** Digest

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                    |
| --------------------------------- |
| [item 0](#policy_digest_anyOf_i0) |
| [item 1](#policy_digest_anyOf_i1) |

#### <a name="policy_digest_anyOf_i0"></a>5.2.1. Property `item 0`

|                           |                                                                                                     |
| ------------------------- | --------------------------------------------------------------------------------------------------- |
| **Type**                  | `object`                                                                                            |
| **Required**              | No                                                                                                  |
| **Additional properties** | [Each additional property must conform to the schema](#policy_digest_anyOf_i0_additionalProperties) |

| Property                                            | Pattern | Type   | Deprecated | Definition | Title/Description |
| --------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| - [](#policy_digest_anyOf_i0_additionalProperties ) | No      | string | No         | -          | -                 |

##### <a name="policy_digest_anyOf_i0_additionalProperties"></a>5.2.1.1. Property `additionalProperties`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

#### <a name="policy_digest_anyOf_i1"></a>5.2.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

### <a name="policy_name"></a>5.3. Property `name`

**Title:** Name

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                  |
| ------------------------------- |
| [item 0](#policy_name_anyOf_i0) |
| [item 1](#policy_name_anyOf_i1) |

#### <a name="policy_name_anyOf_i0"></a>5.3.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

#### <a name="policy_name_anyOf_i1"></a>5.3.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

## <a name="inputAttestations"></a>6. Property `inputAttestations`

**Title:** Inputattestations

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

| Each item of this array must be               | Description                                                        |
| --------------------------------------------- | ------------------------------------------------------------------ |
| [VerdictDescriptor](#inputAttestations_items) | An in-toto ResourceDescriptor: at least one of 'uri' and 'digest'. |

### <a name="inputAttestations_items"></a>6.1. VerdictDescriptor

**Title:** VerdictDescriptor

|                           |                   |
| ------------------------- | ----------------- |
| **Type**                  | `object`          |
| **Required**              | No                |
| **Additional properties** | Not allowed       |
| **Same definition as**    | [policy](#policy) |

**Description:** An in-toto ResourceDescriptor: at least one of `uri` and `digest`.

## <a name="verificationResult"></a>7. Property `verificationResult`

**Title:** Verificationresult

|              |                    |
| ------------ | ------------------ |
| **Type**     | `enum (of string)` |
| **Required** | Yes                |

Must be one of:
* "PASSED"
* "FAILED"

## <a name="verifiedLevels"></a>8. Property `verifiedLevels`

**Title:** Verifiedlevels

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

| Each item of this array must be               | Description |
| --------------------------------------------- | ----------- |
| [verifiedLevels items](#verifiedLevels_items) | -           |

### <a name="verifiedLevels_items"></a>8.1. verifiedLevels items

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

----------------------------------------------------------------------------------------------------------------------------
