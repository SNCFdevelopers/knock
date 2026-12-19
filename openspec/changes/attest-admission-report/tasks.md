## 1. Domain

- [x] 1.1 `admission_report`: the digest a report judged, the mismatch check, the statement
- [x] 1.2 `evidence` on plan and staged entries; the gate carries the reports read

## 2. Use cases and CLI

- [x] 2.1 Read the reports relative to the plan or staged file (exit 3 if unreadable)
- [x] 2.2 `--apply-plan` withholds without a matching report and attests it before signing
- [x] 2.3 `promote` refuses without a matching report and attests it before signing

## 3. Docs

- [x] 3.1 Gate example, explanation, ADR 0070, schemas
