# SignedVerdicts (what sign-verdicts did with each verdict)

- [1. Property `apiVersion`](#apiVersion)
- [2. Property `kind`](#kind)
- [3. Property `entries`](#entries)
  - [3.1. SignedVerdict](#entries_items)
    - [3.1.1. Property `destination`](#entries_items_destination)
    - [3.1.2. Property `digest`](#entries_items_digest)
    - [3.1.3. Property `result`](#entries_items_result)
    - [3.1.4. Property `status`](#entries_items_status)
    - [3.1.5. Property `reason`](#entries_items_reason)
      - [3.1.5.1. Property `item 0`](#entries_items_reason_anyOf_i0)
      - [3.1.5.2. Property `item 1`](#entries_items_reason_anyOf_i1)
      - [3.1.5.3. Property `item 2`](#entries_items_reason_anyOf_i2)
    - [3.1.6. Property `message`](#entries_items_message)
      - [3.1.6.1. Property `item 0`](#entries_items_message_anyOf_i0)
      - [3.1.6.2. Property `item 1`](#entries_items_message_anyOf_i1)

**Title:** SignedVerdicts (what sign-verdicts did with each verdict)

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

**Description:** What `knock sign-verdicts --out` writes, one entry per entry read, in the same order.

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

|              |                    |
| ------------ | ------------------ |
| **Type**     | `const`            |
| **Required** | No                 |
| **Default**  | `"SignedVerdicts"` |

Specific value: `"SignedVerdicts"`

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

| Each item of this array must be | Description                    |
| ------------------------------- | ------------------------------ |
| [SignedVerdict](#entries_items) | What knock did with one entry. |

### <a name="entries_items"></a>3.1. SignedVerdict

**Title:** SignedVerdict

|                           |                       |
| ------------------------- | --------------------- |
| **Type**                  | `object`              |
| **Required**              | No                    |
| **Additional properties** | Not allowed           |
| **Defined in**            | #/$defs/SignedVerdict |

**Description:** What knock did with one entry.

| Property                                     | Pattern | Type             | Deprecated | Definition | Title/Description |
| -------------------------------------------- | ------- | ---------------- | ---------- | ---------- | ----------------- |
| + [destination](#entries_items_destination ) | No      | string           | No         | -          | Destination       |
| + [digest](#entries_items_digest )           | No      | string           | No         | -          | Digest            |
| + [result](#entries_items_result )           | No      | enum (of string) | No         | -          | Result            |
| + [status](#entries_items_status )           | No      | enum (of string) | No         | -          | Status            |
| - [reason](#entries_items_reason )           | No      | Combination      | No         | -          | Reason            |
| - [message](#entries_items_message )         | No      | Combination      | No         | -          | Message           |

#### <a name="entries_items_destination"></a>3.1.1. Property `destination`

**Title:** Destination

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="entries_items_digest"></a>3.1.2. Property `digest`

**Title:** Digest

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

#### <a name="entries_items_result"></a>3.1.3. Property `result`

**Title:** Result

|              |                    |
| ------------ | ------------------ |
| **Type**     | `enum (of string)` |
| **Required** | Yes                |

Must be one of:
* "PASSED"
* "FAILED"

#### <a name="entries_items_status"></a>3.1.4. Property `status`

**Title:** Status

|              |                    |
| ------------ | ------------------ |
| **Type**     | `enum (of string)` |
| **Required** | Yes                |

**Description:** `signed`; `unchanged`: the last verdict already says this on this report, nothing was signed; `absent`: the registry no longer holds the digest; `refused`: the verdict cannot be signed on this image, see `reason`; `failed`: an operational failure, to be retried.

Must be one of:
* "signed"
* "unchanged"
* "absent"
* "refused"
* "failed"

#### <a name="entries_items_reason"></a>3.1.5. Property `reason`

**Title:** Reason

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Why an entry was refused. `report-missing`, `report-mismatch`: the report cannot back a verdict on this image; `report-future-dated`: the report is dated after the clock of knock; `conclusion-mismatch`: the report concludes otherwise, or carries no conclusion; `not-admitted`: the entry says `PASSED`, and the image carries no signature of the admission signer.

| Any of(Option)                           |
| ---------------------------------------- |
| [item 0](#entries_items_reason_anyOf_i0) |
| [item 1](#entries_items_reason_anyOf_i1) |
| [item 2](#entries_items_reason_anyOf_i2) |

##### <a name="entries_items_reason_anyOf_i0"></a>3.1.5.1. Property `item 0`

|              |                    |
| ------------ | ------------------ |
| **Type**     | `enum (of string)` |
| **Required** | No                 |

Must be one of:
* "report-missing"
* "report-mismatch"
* "report-future-dated"
* "conclusion-mismatch"

##### <a name="entries_items_reason_anyOf_i1"></a>3.1.5.2. Property `item 1`

|              |         |
| ------------ | ------- |
| **Type**     | `const` |
| **Required** | No      |

Specific value: `"not-admitted"`

##### <a name="entries_items_reason_anyOf_i2"></a>3.1.5.3. Property `item 2`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

#### <a name="entries_items_message"></a>3.1.6. Property `message`

**Title:** Message

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Why an entry was refused or failed, for a person.

| Any of(Option)                            |
| ----------------------------------------- |
| [item 0](#entries_items_message_anyOf_i0) |
| [item 1](#entries_items_message_anyOf_i1) |

##### <a name="entries_items_message_anyOf_i0"></a>3.1.6.1. Property `item 0`

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |

##### <a name="entries_items_message_anyOf_i1"></a>3.1.6.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

----------------------------------------------------------------------------------------------------------------------------
