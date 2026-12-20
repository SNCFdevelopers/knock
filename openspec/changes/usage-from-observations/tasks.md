## 1. Domain

- [ ] 1.1 `usage`: OTLP JSON reading (logs, metrics, entity events), matching by digest set or by
      name and tag, the newest sighting, staleness and depth checks

## 2. Adapters, use case, CLI

- [ ] 2.1 The `otlp-file` source over a directory, with its fake and an internal cache
- [ ] 2.2 The composite use case: index, platform manifests and configs through `RegistryPort`,
      then every source
- [ ] 2.3 `knock usage answer` and `KNOCK_USAGE_SOURCES` in `config.py`

## 3. Examples and docs

- [ ] 3.1 Collector configurations: Kubernetes (`k8sattributes`), Docker (`docker_stats`), CSV
      (`filelog` with `csv_parser`), each writing OTLP JSON with the `file` exporter
- [ ] 3.2 How-to on purging tags, an ADR, the architecture model

## 4. Upstream

- [ ] 4.1 Propose `container.image.repo_digests` in the `docker_stats` receiver
