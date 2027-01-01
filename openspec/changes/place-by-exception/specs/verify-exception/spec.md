## ADDED Requirements

### Requirement: verify tells an image placed by exception

`knock verify --require exception` SHALL pass only when a signature-verified exception on the digest
says who decided, why and when. Its detail SHALL give the three.

#### Scenario: Placed by exception

- **WHEN** the digest carries a verified exception
- **THEN** `--require exception` exits 0, and `--require verdict` and `--require image-signature` exit 1

#### Scenario: Placed without a decision

- **WHEN** the digest carries no exception
- **THEN** `--require exception` exits 1
