# CivicWatch

CivicWatch monitors public datasets and APIs for availability, content, and structural changes. It stores reviewable JSON baselines and classifies removed fields, changed JSON types, removed CSV columns, and compatible additions.

It is designed for open-data maintainers, civic technologists, journalists, and downstream users who need an auditable answer to “what changed?”

## Install and run

```bash
python -m pip install -e .
cp examples/sources.yml sources.yml
civicwatch snapshot sources.yml --state-dir snapshots
civicwatch check sources.yml --state-dir snapshots --report report.json
```

Exit code `1` means a source changed or a baseline is missing. Exit code `2` means the registry or fetch failed. Pass `--update` only after reviewing a change and deciding to accept the current response as the new baseline.

## Registry

```yaml
sources:
  - id: city-statistics
    url: https://data.example.org/statistics.json
    format: json
    license: CC-BY-4.0
    owner: Example Open Data Team
```

Supported formats are JSON, CSV, TSV, and text. `auto` detection is the default. Downloads are capped at 20 MiB.

## GitHub Actions

`examples/watch.yml` shows a least-privilege scheduled workflow. A production workflow can turn exit code `1` and `civicwatch-report.json` into a deduplicated GitHub Issue using an issue-creation action of your choice.

## Development

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

## License

MIT
