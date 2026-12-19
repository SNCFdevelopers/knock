## 1. Domain

- [x] 1.1 `verdict`: the VSA model, the admission verdict, the scan verdict, the reader
- [x] 1.2 `verify`: the `verdict` requirement replaces `scan-pass`

## 2. Ports, adapters, use cases

- [x] 2.1 The attestor port reads verdicts through `predicates`; `verify` and `scan/v1` removed
- [x] 2.2 Admission signs the verdict after the report, before the image signature
- [x] 2.3 `attach --fail-on` signs its verdict

## 3. Docs

- [x] 3.1 Explanation, how-tos, Kyverno example, schema, ADR 0071, architecture model
