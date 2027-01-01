## MODIFIED Requirements

### Requirement: under the gate, only approved placements are signed

With `--apply-plan`, a policy with `admit: true` SHALL sign an image only when an approved operation
placed it. The attestation backfill on an already placed digest SHALL attest without signing.
Without the gate, `admit: true` SHALL be
refused (`image-signature`).

#### Scenario: Approved import of an admitted policy is signed

- **WHEN** an `admit: true` policy's import is approved by the filtered plan
- **THEN** the placed digest is attested and signed

#### Scenario: Backfill under the gate attests without signing

- **WHEN** an `admit: true` policy's kept tag lacks its attestation and the run uses `--apply-plan`
- **THEN** the digest is attested and not signed
