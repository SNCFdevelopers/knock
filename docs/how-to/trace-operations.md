# Trace plans, placements and rebuilds

`knock reconcile` and `knock promote` can send an OpenTelemetry span for each plan, placement and
rebuild. Use them to learn whether copies and rebuilds work, without reading logs. Any backend that
accepts OTLP over HTTP will do.

## 1. Turn it on

Name your collector with the standard variable:

```bash
export OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4318
knock reconcile policies/
```

The runtime image holds everything it needs. From a Python package, install the extra first:
`pip install 'knock-oci[otel]'`.

There is no `KNOCK_*` variable. The SDK reads the other
[standard variables](https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/)
itself:

| Variable | Effect |
| --- | --- |
| `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` | One of them turns the spans on. |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | `http/protobuf`, the default, is the only one knock sends. |
| `OTEL_RESOURCE_ATTRIBUTES` | Adds attributes to every span, such as `service.instance.id=prod`. Without it, knock sends no instance. |
| `OTEL_SERVICE_NAME` | Replaces the service name, `knock`. Leave it unset where several tools share an environment. |
| `OTEL_SDK_DISABLED=true`, `OTEL_TRACES_EXPORTER=none` | Turns the spans off again. |
| `TRACEPARENT`, `TRACESTATE` | The trace of the caller, which the spans join. |

## 2. Join the trace of the caller

An orchestrator that runs knock sets `TRACEPARENT` in its environment, in the
[W3C format](https://www.w3.org/TR/trace-context/#traceparent-header). The spans of knock then sit
under the span it names. Without it, each run is a trace of its own.

> [!NOTE]
> A `TRACEPARENT` that ends with `-00` says that the caller does not record its trace. knock then
> sends no span either.

## 3. Read the spans

| Span | One per |
| --- | --- |
| `knock reconcile`, `knock promote` | run: the parent of the others |
| `knock plan` | image a policy selects, for each destination |
| `knock place` | image copied, promoted or withheld, and skill placed |
| `knock rebuild` | image built through a transform or a repair, placed in the same span |

| Attribute | Value |
| --- | --- |
| `knock.policy.name` | The policy. |
| `container.image.name` | The repository the image was read in: its source, or staging for `knock promote`. |
| `container.image.tags` | The tag it was read by. |
| `oci.manifest.digest` | The digest in that repository: the one a report judged. |
| `knock.destination` | Where it goes: the repository for a plan, with the tag for the others. |
| `knock.outcome` | `imported`, `updated`, `staged`, `skipped`, `withheld`, or `aliased` for a skill whose ref name alone moved. Absent when the operation failed. |
| `knock.withheld.reason` | Why an approved image was withheld, such as `report-missing`. |
| `error.type` | The class of the error, such as `RegctlError`. Its message stays in the log. |

A `knock plan` in error has no digest: knock could not read it. It has no tag either when a whole
repository could not be listed. A skill comes from git: its plan names the policy only, and its
placement names the artifact that was pushed.

## 4. Tell a failure from a refusal

The status of a span says whether knock worked:

- `OK`: it did what it decided, **including when it withheld an image** for want of an accepted
  verdict. Look at `knock.outcome`.
- `ERROR`: a registry did not answer, a build or its probe failed, a signature could not be written.

To get a failure rate, divide the `ERROR` spans by all the spans named `knock plan`, `knock place` and
`knock rebuild`. Leave out the spans of the runs, which are in error as soon as one operation is.

Deleting a tag, moving an alias or signing an image already placed has no span of its own. A failure
there shows on the span of the run.

## When the collector does not answer

What knock places and its exit code stay the same. At the end of the run, knock waits up to 5 seconds
to send what is left, then logs a warning and exits. The same holds for an invalid `OTEL_*` variable.
