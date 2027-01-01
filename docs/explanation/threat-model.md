# Threat model: who can forge what

A signed verdict is worth what its signers and its readers are worth. This page says, for each
actor, what they can forge, which check catches it, and what nothing catches. It covers knock,
[regis](https://github.com/SNCFdevelopers/regis) and [uske](https://github.com/SNCFdevelopers/uske).

"The reader" is `knock verify` with its default checks, or the
[Kyverno example](../reference/examples/admission.md). Without a reader, nothing refuses an image.
Whoever holds a key also needs to push to the registry, to attach what they sign.

## What a signed verdict proves

The holder of a trusted key stated that this digest was judged, on this report, under this playbook,
with this result.

It does not prove that:

- **the report is true.** regis does not sign its reports. knock checks that the report names the
  digest, names one playbook and concludes the same. It does not run the analysis again;
- **the image is safe.** The verdict says that the rules passed on what the scanners found that day;
- **the playbook is the one you expect.** The verdict names it, and no reader compares that name;
- **knock admitted the image.** Only the image signature says so. A reader needs both;
- **the image belongs under this tag.** The signature binds a digest, and the verdict a digest and a
  repository. Neither names a tag.

## Who can forge what

| Actor | Can forge | What catches it | What nothing catches |
|---|---|---|---|
| **Holder of the admission key** | Everything a reader asks for: the image signature, the verdict, the report and the lineage, on any image | The `uske` census, if the image is in the registry and no journal line records its placement | The forgery itself. Readers accept the image |
| **Holder of the re-judgment key** | The verdict of any image: a `PASSED` that hides a `FAILED`, or a `FAILED` that stops a sound image | The image signature: an image that was never admitted stays refused | A false `PASSED` on an admitted image |
| **Orchestrator** (`uske`, or whoever controls its jobs) | The report. knock then signs the image and the verdict with the real key | knock refuses a report on another digest, or one that does not conclude the same | An invented report that says `accepted`. Only a new analysis, compared with the signed report, shows it |
| **Whoever can push to the registry** | The stamp and the SBOM referrer, which are not signed. A tag moved to another admitted image of the same repository | The signatures: new content is refused. The verdict: an admitted image copied to another repository is refused, because the verdict names the first one. Deploying by digest defeats a moved tag. The `uske` census reports most forged stamps | The removal of a `FAILED`. The older `PASSED` holds again, until it is too old |
| **Whoever administers the journal and the kept reports** | A line that says an image was accepted, with a report to match. At the next screening, `uske` hands it over and knock admits the image | Only images that a policy selects. `uske` checks a kept report against the sha256 it is named after, and never hands over one that was altered. In a versioned bucket, an overwrite or a deletion leaves a trace | The false line itself: `uske` does not check who wrote it. With a false report under its own sha256, it passes. An administrator can also delete the trace |

Two more actors decide without forging anything:

- **Whoever merges policies and playbooks** chooses what "accepted" means, and can place an image by
  exception. knock signs the name that the exception gives, and does not check it. Review these
  changes as you would review access to the admission key.
- **Whoever administers the reader** chooses the trusted keys and the tolerated age, or turns the
  check off.

You also trust the software that runs: regis, its scanners and their databases, knock, BuildKit,
cosign and the registry.

## What the separate re-judgment key protects against

It protects against **the theft of that one key**. Whoever steals it cannot admit an image.

It does not protect against:

- **the theft of the admission key**, which readers also trust for verdicts. That key alone admits an
  image and judges it;
- **the takeover of an orchestrator that can reach both keys.** With `uske`, both secrets are in one
  namespace, or in one GitHub Actions job. Whoever controls it uses both.

To gain more, keep the admission key where the orchestrator cannot use it at will, such as a KMS that
logs each signature. The orchestrator still chooses the reports that knock signs.

## A reader that does not trust the re-judgment key

It does not see the `FAILED` that this key signs, and nothing warns it. It keeps reading the older
`PASSED` of the admission. **Only the age limit then bounds the delay**: 7 days by default with
`knock verify`, 30 days in the Kyverno example, counted from the analysis.

[Make every reader trust the key](../how-to/sign-a-rejudgment.md#4-make-the-readers-trust-the-key),
for verdicts only, before the first re-judgment.

The age limit does not stop everyone. Whoever holds a trusted key writes the dates. Readers refuse a
date in the future, so a forged verdict ages like any other, but its signer can sign a new one.

## Known limits

- **Images from other registries.** The Kyverno example checks only the images its
  `matchImageReferences` covers. It lets every other image run: refuse other registries with a policy
  of their own.
- **Images admitted in place.** `knock admit` opens a second way in, which passes through no policy. The
  list in `KNOCK_ADMIT_IN_PLACE` prevents a mistake. It does not stop whoever holds the admission key,
  nor whoever can change the settings of the job. An external image pushed to a declared repository
  can be admitted there, if its report accepts it. knock signs that it did not place the image, not
  where the image comes from.
- **A rebuild that inherits its verdict.** A rebuild that only adds to its source is not judged
  again. A flaw that the added content brings is not in the report. The next analysis of the placed
  image can find it.
- **Tags.** A reader compares the repository that the verdict names with the one it reads, not the
  tag. A tag moved to another admitted image of the same repository still passes, such as an older
  version, unless the image is deployed by digest.
- **Declared replicas.** A reader told that one registry replicates another
  ([`KNOCK_VERIFY_REMAP_IDENTITY`](../how-to/verify-gate.md#read-a-replicated-registry)) trusts that
  statement. Whoever can push to the replica still cannot pass one image for another.
- **The fingerprint of a local playbook** covers its rules, not its tiers. A change to which tiers
  accept an image does not show in the verdict.
- **Coverage.** `knock audit` reads the stamp, which is not signed: it finds what bypassed the front
  door by mistake, not someone who forged a stamp. `knock audit --signed` finds an attestation
  without verifying it. The `uske` census compares the stamp with the journals. A forged stamp dated
  before the journal began comes out as undetermined.
- **No log.** With a key and no transparency log, nothing tells a signature made before a theft from
  one made after. Nothing lists what the key signed.
- **Running Pods.** Kyverno checks a Pod when it is created or updated. A `FAILED` signed later does
  not stop it.
- **Images placed by exception** carry neither an image signature nor a verdict. A reader refuses
  them, and an exception at the cluster lets them run without any proof.
