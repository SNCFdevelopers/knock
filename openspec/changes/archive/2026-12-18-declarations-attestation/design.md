# Design

## D1. A block of its own

The template describes annotations, and these are no longer annotations. `declarations` takes
the predicate's shape as is, so knock translates nothing. Names are lower case, one level of
field, string values of 1 to 1024 characters. regis validates the names on read.

## D2. The predicate carries its time

regis keeps the most recent verified statement. A key-signed bundle has no transparency-log
time, so the predicate carries `attested_at` next to `analyzers`.

## D3. Attest again only on a change

A kept digest is read back only when one of its referrers names the declarations type
(`dev.sigstore.bundle.predicateType`, written by cosign v3). Otherwise knock knows there is no
statement, and attests when the policy declares something. A change is any difference with the
latest statement's `analyzers`. The run reports it as `attested`, with the reason
`declarations-changed`.

## D4. Placement stays as it was

A new or backfilled digest gets the statement with its `transform/v1` attestation, before the
image signature. Re-attesting a kept digest never signs the image again.

## D5. Upstream `io.regis.*` stays

knock no longer writes the namespace, so deleting the producer's keys would only erase them.
