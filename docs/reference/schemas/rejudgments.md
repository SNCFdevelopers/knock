# Rejudgments (the verdicts knock sign-verdicts signs)

- [1. Property `apiVersion`](#apiVersion)
- [2. Property `kind`](#kind)
- [3. Property `entries`](#entries)
  - [3.1. Rejudgment](#entries_items)
    - [3.1.1. Property `destination`](#entries_items_destination)
    - [3.1.2. Property `digest`](#entries_items_digest)
    - [3.1.3. Property `result`](#entries_items_result)
    - [3.1.4. Property `evidence`](#entries_items_evidence)
      - [3.1.4.1. Property `report`](#entries_items_evidence_report)

**Title:** Rejudgments (the verdicts knock sign-verdicts signs)

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

**Description:** What `knock sign-verdicts --rejudgments` reads.

| Property                     | Pattern | Type  | Deprecated | Definition | Title/Description |
| ---------------------------- | ------- | ----- | ---------- | ---------- | ----------------- |
| - [apiVersion](#apiVersion ) | No      | const | No         | -          | Apiversion        |
| - [kind](#kind )             | No      | const | No         | -          | Kind              |
| - [entries](#entries )       | No      | array | No         | -          | Entries           |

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

|              |                 |
| ------------ | --------------- |
| **Type**     | `const`         |
| **Required** | No              |
| **Default**  | `"Rejudgments"` |

Specific value: `"Rejudgments"`

## <a name="entries"></a>3. Property `entries`

**Title:** Entries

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

| Each item of this array must be | Description                     |
| ------------------------------- | ------------------------------- |
| [Rejudgment](#entries_items)    | One placed image, judged again. |

### <a name="entries_items"></a>3.1. Rejudgment

**Title:** Rejudgment

|                           |                    |
| ------------------------- | ------------------ |
| **Type**                  | `object`           |
| **Required**              | No                 |
| **Additional properties** | Not allowed        |
| **Defined in**            | #/$defs/Rejudgment |

**Description:** One placed image, judged again.

| Property                                     | Pattern | Type             | Deprecated | Definition          | Title/Description |
| -------------------------------------------- | ------- | ---------------- | ---------- | ------------------- | ----------------- |
| + [destination](#entries_items_destination ) | No      | string           | No         | -                   | Destination       |
| + [digest](#entries_items_digest )           | No      | string           | No         | -                   | Digest            |
| + [result](#entries_items_result )           | No      | enum (of string) | No         | -                   | Result            |
| + [evidence](#entries_items_evidence )       | No      | object           | No         | In #/$defs/Evidence | Evidence          |

#### <a name="entries_items_destination"></a>3.1.1. Property `destination`

**Title:** Destination

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Repository the image is placed in, e.g. `harbor.corp/hub/redis`. No tag.

| Restrictions                      |                                                                                                                 |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^[^@\s]+/[^@:\s]+$``` [Test](https://regex101.com/?regex=%5E%5B%5E%40%5Cs%5D%2B%2F%5B%5E%40%3A%5Cs%5D%2B%24) |

#### <a name="entries_items_digest"></a>3.1.2. Property `digest`

**Title:** Digest

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Digest of the placed image, which the verdict is signed on.

| Restrictions                      |                                                                                                     |
| --------------------------------- | --------------------------------------------------------------------------------------------------- |
| **Must match regular expression** | ```^sha256:[0-9a-f]{64}$``` [Test](https://regex101.com/?regex=%5Esha256%3A%5B0-9a-f%5D%7B64%7D%24) |

#### <a name="entries_items_result"></a>3.1.3. Property `result`

**Title:** Result

|              |                    |
| ------------ | ------------------ |
| **Type**     | `enum (of string)` |
| **Required** | Yes                |

**Description:** What the orchestrator decided on the report. knock judges nothing, and refuses a result that the report does not conclude: `PASSED` needs `accepted`, `FAILED` needs `refused`.

Must be one of:
* "PASSED"
* "FAILED"

#### <a name="entries_items_evidence"></a>3.1.4. Property `evidence`

**Title:** Evidence

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | Yes              |
| **Additional properties** | Not allowed      |
| **Defined in**            | #/$defs/Evidence |

**Description:** The regis report that holds the new judgment. It must be about the placed digest, or about the source whose verdict the image inherits.

| Property                                    | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------- | ------- | ------ | ---------- | ---------- | ----------------- |
| + [report](#entries_items_evidence_report ) | No      | string | No         | -          | Report            |

##### <a name="entries_items_evidence_report"></a>3.1.4.1. Property `report`

**Title:** Report

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** Path of the regis report (JSON) the verdict was reached on, relative to this document. knock checks that it judged the approved digest, and signs it on the placed digest as https://regis.dev/predicate/report/v1.

----------------------------------------------------------------------------------------------------------------------------
