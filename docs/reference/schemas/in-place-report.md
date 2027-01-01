# Admission in place attestation predicate (in-toto SCAI v0.3)

- [1. Property `attributes`](#attributes)
  - [1.1. InPlaceAttribute](#attributes_items)
    - [1.1.1. Property `attribute`](#attributes_items_attribute)

**Title:** Admission in place attestation predicate (in-toto SCAI v0.3)

|                           |             |
| ------------------------- | ----------- |
| **Type**                  | `object`    |
| **Required**              | No          |
| **Additional properties** | Not allowed |

**Description:** A SCAI v0.3 attribute report, as knock writes it on an image admitted in place.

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

| Each item of this array must be       | Description                                                                |
| ------------------------------------- | -------------------------------------------------------------------------- |
| [InPlaceAttribute](#attributes_items) | The SCAI attribute assertion knock writes: knock did not place this image. |

### <a name="attributes_items"></a>1.1. InPlaceAttribute

**Title:** InPlaceAttribute

|                           |                          |
| ------------------------- | ------------------------ |
| **Type**                  | `object`                 |
| **Required**              | No                       |
| **Additional properties** | Not allowed              |
| **Defined in**            | #/$defs/InPlaceAttribute |

**Description:** The SCAI attribute assertion knock writes: knock did not place this image.

| Property                                    | Pattern | Type  | Deprecated | Definition | Title/Description |
| ------------------------------------------- | ------- | ----- | ---------- | ---------- | ----------------- |
| - [attribute](#attributes_items_attribute ) | No      | const | No         | -          | Attribute         |

#### <a name="attributes_items_attribute"></a>1.1.1. Property `attribute`

**Title:** Attribute

|              |                       |
| ------------ | --------------------- |
| **Type**     | `const`               |
| **Required** | No                    |
| **Default**  | `"ADMITTED_IN_PLACE"` |

Specific value: `"ADMITTED_IN_PLACE"`

----------------------------------------------------------------------------------------------------------------------------
