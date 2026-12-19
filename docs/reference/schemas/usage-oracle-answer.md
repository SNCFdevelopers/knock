# UsageAnswer (what a usage oracle prints on stdout)

- [1. Property `last_seen`](#last_seen)
  - [1.1. Property `item 0`](#last_seen_anyOf_i0)
  - [1.2. Property `item 1`](#last_seen_anyOf_i1)
- [2. Property `detail`](#detail)

**Title:** UsageAnswer (what a usage oracle prints on stdout)

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `object`         |
| **Required**              | No               |
| **Additional properties** | Any type allowed |

**Description:** What a usage oracle prints on stdout (published as usage-oracle-answer.schema.json).

`last_seen` null or absent means genuinely unseen (purgeable). A present but malformed
timestamp fails validation (fail-closed): a bad value never passes for "unseen".

| Property                     | Pattern | Type        | Deprecated | Definition | Title/Description |
| ---------------------------- | ------- | ----------- | ---------- | ---------- | ----------------- |
| - [last_seen](#last_seen )   | No      | Combination | No         | -          | Last Seen         |
| - [detail](#detail )         | No      | string      | No         | -          | Detail            |
| - [](#additionalProperties ) | No      | object      | No         | -          | -                 |

## <a name="last_seen"></a>1. Property `last_seen`

**Title:** Last Seen

|                           |                  |
| ------------------------- | ---------------- |
| **Type**                  | `combining`      |
| **Required**              | No               |
| **Additional properties** | Any type allowed |
| **Default**               | `null`           |

**Description:** Last time the image was seen in production (ISO-8601), or null if never.

| Any of(Option)                |
| ----------------------------- |
| [item 0](#last_seen_anyOf_i0) |
| [item 1](#last_seen_anyOf_i1) |

### <a name="last_seen_anyOf_i0"></a>1.1. Property `item 0`

|              |             |
| ------------ | ----------- |
| **Type**     | `string`    |
| **Required** | No          |
| **Format**   | `date-time` |

### <a name="last_seen_anyOf_i1"></a>1.2. Property `item 1`

|              |        |
| ------------ | ------ |
| **Type**     | `null` |
| **Required** | No     |

## <a name="detail"></a>2. Property `detail`

**Title:** Detail

|              |          |
| ------------ | -------- |
| **Type**     | `string` |
| **Required** | No       |
| **Default**  | `""`     |

**Description:** Free text kept with the observation.

----------------------------------------------------------------------------------------------------------------------------
