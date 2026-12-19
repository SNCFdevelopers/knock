# regis contracts

Copies of the schemas regis publishes for what knock writes for it. A contract test
validates knock's output against each copy, so a change on either side shows here.

| File | regis source | Read by |
| --- | --- | --- |
| `declarations-v1.schema.json` | `regis/schemas/predicate/declarations-v1.schema.json` | `tests/unit/domain/test_declarations_contract.py` |

Refresh with `mise run contracts`, then run the tests: a failure means regis changed the
contract and knock must follow, in the same pull request as the refreshed copy.
