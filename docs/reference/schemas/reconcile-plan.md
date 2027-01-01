# ReconcilePlan (the gate's plan file)

- [1. Property `apiVersion`](#apiVersion)
- [2. Property `kind`](#kind)
- [3. Property `operations`](#operations)
  - [3.1. PlannedOperation](#operations_items)
    - [3.1.1. Property `policy`](#operations_items_policy)
    - [3.1.2. Property `kind`](#operations_items_kind)
    - [3.1.3. Property `destination`](#operations_items_destination)
    - [3.1.4. Property `tag`](#operations_items_tag)
    - [3.1.5. Property `source`](#operations_items_source)
    - [3.1.6. Property `sourceTag`](#operations_items_sourceTag)
    - [3.1.7. Property `sourceDigest`](#operations_items_sourceDigest)
    - [3.1.8. Property `transformed`](#operations_items_transformed)
    - [3.1.9. Property `remediate`](#operations_items_remediate)
      - [3.1.9.1. Property `RemediationOrder`](#operations_items_remediate_anyOf_i0)
        - [3.1.9.1.1. Property `epoch`](#operations_items_remediate_anyOf_i0_epoch)
      - [3.1.9.2. Property `item 1`](#operations_items_remediate_anyOf_i1)
    - [3.1.10. Property `evidence`](#operations_items_evidence)
      - [3.1.10.1. Property `Evidence`](#operations_items_evidence_anyOf_i0)
        - [3.1.10.1.1. Property `report`](#operations_items_evidence_anyOf_i0_report)
      - [3.1.10.2. Property `item 1`](#operations_items_evidence_anyOf_i1)
    - [3.1.11. Property `exception`](#operations_items_exception)
      - [3.1.11.1. Property `PlacementException`](#operations_items_exception_anyOf_i0)
        - [3.1.11.1.1. Property `by`](#operations_items_exception_anyOf_i0_by)
        - [3.1.11.1.2. Property `why`](#operations_items_exception_anyOf_i0_why)
        - [3.1.11.1.3. Property `at`](#operations_items_exception_anyOf_i0_at)
      - [3.1.11.2. Property `item 1`](#operations_items_exception_anyOf_i1)
    - [3.1.12. Property `remediated`](#operations_items_remediated)
    - [3.1.13. Property `staged`](#operations_items_staged)
    - [3.1.14. Property `transformVersion`](#operations_items_transformVersion)
      - [3.1.14.1. Property `item 0`](#operations_items_transformVersion_anyOf_i0)
      - [3.1.14.2. Property `item 1`](#operations_items_transformVersion_anyOf_i1)

**Title:** ReconcilePlan (the gate's plan file)

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

| Property                     | Pattern | Type  | Deprecated | Definition | Title/Description |
| ---------------------------- | ------- | ----- | ---------- | ---------- | ----------------- |
| - [apiVersion](#apiVersion ) | No      | const | No         | -          | Apiversion        |
| - [kind](#kind )             | No      | const | No         | -          | Kind              |
| - [operations](#operations ) | No      | array | No         | -          | Operations        |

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

|              |                   |
| ------------ | ----------------- |
| **Type**     | `const`           |
| **Required** | No                |
| **Default**  | `"ReconcilePlan"` |

Specific value: `"ReconcilePlan"`

## <a name="operations"></a>3. Property `operations`

**Title:** Operations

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

| Each item of this array must be       | Description |
| ------------------------------------- | ----------- |
| [PlannedOperation](#operations_items) | -           |

### <a name="operations_items"></a>3.1. PlannedOperation

**Title:** PlannedOperation

|                           |                          |
| ------------------------- | ------------------------ |
| **Type**                  | `object`                 |
| **Required**              | No                       |
| **Additional properties** | Not allowed              |
| **Defined in**            | #/$defs/PlannedOperation |

| Property                                                  | Pattern | Type             | Deprecated | Definition | Title/Description                                                                                                                                                                                                                                                                                                                                                                                                  |
| --------------------------------------------------------- | ------- | ---------------- | ---------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| + [policy](#operations_items_policy )                     | No      | string           | No         | -          | Policy                                                                                                                                                                                                                                                                                                                                                                                                             |
| + [kind](#operations_items_kind )                         | No      | enum (of string) | No         | -          | Kind                                                                                                                                                                                                                                                                                                                                                                                                               |
| + [destination](#operations_items_destination )           | No      | string           | No         | -          | Destination                                                                                                                                                                                                                                                                                                                                                                                                        |
| + [tag](#operations_items_tag )                           | No      | string           | No         | -          | Tag                                                                                                                                                                                                                                                                                                                                                                                                                |
| + [source](#operations_items_source )                     | No      | string           | No         | -          | Source                                                                                                                                                                                                                                                                                                                                                                                                             |
| + [sourceTag](#operations_items_sourceTag )               | No      | string           | No         | -          | Sourcetag                                                                                                                                                                                                                                                                                                                                                                                                          |
| + [sourceDigest](#operations_items_sourceDigest )         | No      | string           | No         | -          | Sourcedigest                                                                                                                                                                                                                                                                                                                                                                                                       |
| - [transformed](#operations_items_transformed )           | No      | boolean          | No         | -          | Transformed                                                                                                                                                                                                                                                                                                                                                                                                        |
| - [remediate](#operations_items_remediate )               | No      | Combination      | No         | -          | -                                                                                                                                                                                                                                                                                                                                                                                                                  |
| - [evidence](#operations_items_evidence )                 | No      | Combination      | No         | -          | Written by the orchestrator on an approved operation: what it was judged on. Not part of the key. Required when the policy admits: without it, or when the report judged another digest, the operation is withheld.                                                                                                                                                                                                |
| - [exception](#operations_items_exception )               | No      | Combination      | No         | -          | Written by the orchestrator: a person places this image despite its verdict. Not part of the key. knock places and stamps the image without admitting it, even when the policy admits, and signs the exception on the placed digest. Exclusive with \`evidence\` and \`remediate\`. An image that staging would hold is withheld (\`exception-staged\`): the exception names the source digest, not the built one. |
| - [remediated](#operations_items_remediated )             | No      | boolean          | No         | -          | Remediated                                                                                                                                                                                                                                                                                                                                                                                                         |
| - [staged](#operations_items_staged )                     | No      | boolean          | No         | -          | Staged                                                                                                                                                                                                                                                                                                                                                                                                             |
| - [transformVersion](#operations_items_transformVersion ) | No      | Combination      | No         | -          | Transformversion                                                                                                                                                                                                                                                                                                                                                                                                   |

#### <a name="operations_items_policy"></a>3.1.1. Property `policy`

**Title:** Policy

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="operations_items_kind"></a>3.1.2. Property `kind`

**Title:** Kind

|              |                    |
| ------------ | ------------------ |
| **Type**     | `enum (of string)` |
| **Required** | Yes                |

Must be one of:
* "import"
* "update"
* "rebuild"

#### <a name="operations_items_destination"></a>3.1.3. Property `destination`

**Title:** Destination

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="operations_items_tag"></a>3.1.4. Property `tag`

**Title:** Tag

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="operations_items_source"></a>3.1.5. Property `source`

**Title:** Source

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="operations_items_sourceTag"></a>3.1.6. Property `sourceTag`

**Title:** Sourcetag

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="operations_items_sourceDigest"></a>3.1.7. Property `sourceDigest`

**Title:** Sourcedigest

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="operations_items_transformed"></a>3.1.8. Property `transformed`

**Title:** Transformed

|              |           |
| ------------ | --------- |
| **Type**     | `boolean` |
| **Required** | No        |
| **Default**  | `false`   |

#### <a name="operations_items_remediate"></a>3.1.9. Property `remediate`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                                           |
| -------------------------------------------------------- |
| [RemediationOrder](#operations_items_remediate_anyOf_i0) |
| [item 1](#operations_items_remediate_anyOf_i1)           |

##### <a name="operations_items_remediate_anyOf_i0"></a>3.1.9.1. Property `RemediationOrder`

**Title:** RemediationOrder

|                           |                          |
| ------------------------- | ------------------------ |
| **Type**                  | `object`                 |
| **Required**              | No                       |
| **Additional properties** | Not allowed              |
| **Defined in**            | #/$defs/RemediationOrder |

| Property                                               | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| + [epoch](#operations_items_remediate_anyOf_i0_epoch ) | No      | string | No         | -          | Epoch             |

###### <a name="operations_items_remediate_anyOf_i0_epoch"></a>3.1.9.1.1. Property `epoch`

**Title:** Epoch

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

| Restrictions                      |                                                                                                       |
| --------------------------------- | ----------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^[A-Za-z0-9._-]{1,64}$``` [Test](https://regex101.com/?regex=%5E%5BA-Za-z0-9._-%5D%7B1%2C64%7D%24) |

##### <a name="operations_items_remediate_anyOf_i1"></a>3.1.9.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="operations_items_evidence"></a>3.1.10. Property `evidence`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Written by the orchestrator on an approved operation: what it was judged on. Not part of the key. Required when the policy admits: without it, or when the report judged another digest, the operation is withheld.

| Any of(Option)                                  |
| ----------------------------------------------- |
| [Evidence](#operations_items_evidence_anyOf_i0) |
| [item 1](#operations_items_evidence_anyOf_i1)   |

##### <a name="operations_items_evidence_anyOf_i0"></a>3.1.10.1. Property `Evidence`

**Title:** Evidence

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Not allowed      |
| **Defined in**            | #/$defs/Evidence |

**Description:** What the orchestrator judged an operation on, handed to knock to attest (#376).

| Property                                                | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [report](#operations_items_evidence_anyOf_i0_report ) | No      | string | No         | -          | Report            |

###### <a name="operations_items_evidence_anyOf_i0_report"></a>3.1.10.1.1. Property `report`

**Title:** Report

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Path of the regis report (JSON) the verdict was reached on, relative to this document. knock checks that it judged the approved digest, and signs it on the placed digest as https://regis.dev/predicate/report/v1.

##### <a name="operations_items_evidence_anyOf_i1"></a>3.1.10.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="operations_items_exception"></a>3.1.11. Property `exception`

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Written by the orchestrator: a person places this image despite its verdict. Not part of the key. knock places and stamps the image without admitting it, even when the policy admits, and signs the exception on the placed digest. Exclusive with `evidence` and `remediate`. An image that staging would hold is withheld (`exception-staged`): the exception names the source digest, not the built one.

| Any of(Option)                                             |
| ---------------------------------------------------------- |
| [PlacementException](#operations_items_exception_anyOf_i0) |
| [item 1](#operations_items_exception_anyOf_i1)             |

##### <a name="operations_items_exception_anyOf_i0"></a>3.1.11.1. Property `PlacementException`

**Title:** PlacementException

|                           |                            |
| ------------------------- | -------------------------- |
| **Type**                  | `object`                   |
| **Required**              | No                         |
| **Additional properties** | Not allowed                |
| **Defined in**            | #/$defs/PlacementException |

**Description:** The decision of a person to place an image despite its verdict.

| Property                                           | Pattern | Type   | Deprecated | Definition | Title/Description |
| -------------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [by](#operations_items_exception_anyOf_i0_by )   | No      | string | No         | -          | By                |
| + [why](#operations_items_exception_anyOf_i0_why ) | No      | string | No         | -          | Why               |
| + [at](#operations_items_exception_anyOf_i0_at )   | No      | string | No         | -          | At                |

###### <a name="operations_items_exception_anyOf_i0_by"></a>3.1.11.1.1. Property `by`

**Title:** By

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** The person who decided.

| Restrictions   |   |
| -------------- | - |
| **Min length** | 1 |

###### <a name="operations_items_exception_anyOf_i0_why"></a>3.1.11.1.2. Property `why`

**Title:** Why

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** The rationale of the decision.

| Restrictions   |   |
| -------------- | - |
| **Min length** | 1 |

###### <a name="operations_items_exception_anyOf_i0_at"></a>3.1.11.1.3. Property `at`

**Title:** At

|              |             |
| ------------ | ----------- |
| **Type**     | `string`    |
| **Required** | Yes         |
| **Format**   | `date-time` |

**Description:** When the person decided: an RFC 3339 date and time, with its time zone.

##### <a name="operations_items_exception_anyOf_i1"></a>3.1.11.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="operations_items_remediated"></a>3.1.12. Property `remediated`

**Title:** Remediated

|              |           |
| ------------ | --------- |
| **Type**     | `boolean` |
| **Required** | No        |
| **Default**  | `false`   |

#### <a name="operations_items_staged"></a>3.1.13. Property `staged`

**Title:** Staged

|              |           |
| ------------ | --------- |
| **Type**     | `boolean` |
| **Required** | No        |
| **Default**  | `false`   |

#### <a name="operations_items_transformVersion"></a>3.1.14. Property `transformVersion`

**Title:** Transformversion

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

| Any of(Option)                                        |
| ----------------------------------------------------- |
| [item 0](#operations_items_transformVersion_anyOf_i0) |
| [item 1](#operations_items_transformVersion_anyOf_i1) |

##### <a name="operations_items_transformVersion_anyOf_i0"></a>3.1.14.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

##### <a name="operations_items_transformVersion_anyOf_i1"></a>3.1.14.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

----------------------------------------------------------------------------------------------------------------------------
