# Exception attestation predicate (in-toto SCAI v0.3)

- [1. Property `attributes`](#attributes)
  - [1.1. ExceptionAttribute](#attributes_items)
    - [1.1.1. Property `attribute`](#attributes_items_attribute)
    - [1.1.2. Property `conditions`](#attributes_items_conditions)
      - [1.1.2.1. Property `by`](#attributes_items_conditions_by)
      - [1.1.2.2. Property `why`](#attributes_items_conditions_why)
      - [1.1.2.3. Property `at`](#attributes_items_conditions_at)

**Title:** Exception attestation predicate (in-toto SCAI v0.3)

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

**Description:** A SCAI v0.3 attribute report, as knock writes it on an image placed by exception.

| Property                     | Pattern | Type  | Deprecated | Definition | Title/Description |
| ---------------------------- | ------- | ----- | ---------- | ---------- | ----------------- |
| + [attributes](#attributes ) | No      | array | No         | -          | Attributes        |

## <a name="attributes"></a>1. Property `attributes`

**Title:** Attributes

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

| Each item of this array must be         | Description                                |
| --------------------------------------- | ------------------------------------------ |
| [ExceptionAttribute](#attributes_items) | The SCAI attribute assertion knock writes. |

### <a name="attributes_items"></a>1.1. ExceptionAttribute

**Title:** ExceptionAttribute

|                           |                            |
| ------------------------- | -------------------------- |
| **Type**                  | `object`                   |
| **Required**              | No                         |
| **Additional properties** | Not allowed                |
| **Defined in**            | #/$defs/ExceptionAttribute |

**Description:** The SCAI attribute assertion knock writes.

| Property                                      | Pattern | Type   | Deprecated | Definition                    | Title/Description  |
| --------------------------------------------- | ------- | ------ | ---------- | ----------------------------- | ------------------ |
| - [attribute](#attributes_items_attribute )   | No      | const  | No         | -                             | Attribute          |
| + [conditions](#attributes_items_conditions ) | No      | object | No         | In #/$defs/PlacementException | PlacementException |

#### <a name="attributes_items_attribute"></a>1.1.1. Property `attribute`

**Title:** Attribute

|              |                         |
| ------------ | ----------------------- |
| **Type**     | `const`                 |
| **Required** | No                      |
| **Default**  | `"PLACED_BY_EXCEPTION"` |

Specific value: `"PLACED_BY_EXCEPTION"`

#### <a name="attributes_items_conditions"></a>1.1.2. Property `conditions`

**Title:** PlacementException

|                           |                            |
| ------------------------- | -------------------------- |
| **Type**                  | `object`                   |
| **Required**              | Yes                        |
| **Additional properties** | Not allowed                |
| **Defined in**            | #/$defs/PlacementException |

**Description:** The decision of a person to place an image despite its verdict.

| Property                                   | Pattern | Type   | Deprecated | Definition | Title/Description |
| ------------------------------------------ | ------- | ------ | ---------- | ---------- | ----------------- |
| + [by](#attributes_items_conditions_by )   | No      | string | No         | -          | By                |
| + [why](#attributes_items_conditions_why ) | No      | string | No         | -          | Why               |
| + [at](#attributes_items_conditions_at )   | No      | string | No         | -          | At                |

##### <a name="attributes_items_conditions_by"></a>1.1.2.1. Property `by`

**Title:** By

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** The person who decided.

| Restrictions   |   |
| -------------- | - |
| **Min length** | 1 |

##### <a name="attributes_items_conditions_why"></a>1.1.2.2. Property `why`

**Title:** Why

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | Yes      |

**Description:** The rationale of the decision.

| Restrictions   |   |
| -------------- | - |
| **Min length** | 1 |

##### <a name="attributes_items_conditions_at"></a>1.1.2.3. Property `at`

**Title:** At

|              |             |
| ------------ | ----------- |
| **Type**     | `string`    |
| **Required** | Yes         |
| **Format**   | `date-time` |

**Description:** When the person decided: an RFC 3339 date and time, with its time zone.

----------------------------------------------------------------------------------------------------------------------------
