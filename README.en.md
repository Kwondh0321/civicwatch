# CivicWatch

[한국어](README.md) | English | [Changelog / 변경 기록](CHANGELOG.md)

CivicWatch monitors public datasets and API responses for content and structural changes. It distinguishes removed JSON paths, changed JSON types, removed CSV columns, compatible additions, and content-only changes.

## Install and run

```bash
git clone https://github.com/Kwondh0321/civicwatch.git
cd civicwatch
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install .
civicwatch snapshot examples/sources.yml --state-dir snapshots
civicwatch check examples/sources.yml --state-dir snapshots --report report.json
```

The bundled example uses a local JSON file and works offline. Relative paths are resolved from the registry file. HTTP, HTTPS, and local file sources are supported; downloads are limited to 20 MiB.

Exit status 0 means no change, 1 means a change or missing baseline, and 2 means invalid configuration, collection failure, or I/O failure. Use `--update` only after reviewing and accepting a new response. URL queries and fragments are omitted from stored snapshots to avoid persisting access tokens.

## Registry

```yaml
sources:
  - id: city-statistics
    url: https://data.example.org/statistics.json
    format: json
    license: CC-BY-4.0
    owner: Example Open Data Team
```

CivicWatch samples the first array item when deriving JSON shape and is not a full schema validator.

## Development

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

Licensed under MIT.
