"""Public data snapshot and schema comparison engine."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse, urlunparse

import yaml

MAX_DOWNLOAD_BYTES = 20 * 1024 * 1024


def load_registry(path: Path) -> list[dict[str, Any]]:
    """Load and validate a YAML/JSON source registry."""
    parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    sources = parsed.get("sources") if isinstance(parsed, dict) else None
    if not isinstance(sources, list) or not sources:
        raise ValueError("registry must contain a non-empty 'sources' list")
    seen: set[str] = set()
    validated = []
    for source in sources:
        if (
            not isinstance(source, dict)
            or not isinstance(source.get("id"), str)
            or not isinstance(source.get("url"), str)
        ):
            raise TypeError("every source requires string 'id' and 'url' fields")
        source = {**source}
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", source["id"]):
            raise ValueError(f"invalid source id: {source['id']!r}")
        if source["id"] in seen:
            raise ValueError(f"duplicate source id: {source['id']}")
        parsed_url = urlparse(source["url"])
        if not parsed_url.scheme:
            resolved = (path.parent / parsed_url.path).resolve().as_uri()
            source["url"] = urlunparse(
                urlparse(resolved)._replace(
                    query=parsed_url.query, fragment=parsed_url.fragment
                )
            )
            parsed_url = urlparse(source["url"])
        if parsed_url.scheme not in {"http", "https", "file"}:
            raise ValueError(
                f"unsupported URL scheme for {source['id']!r}: {parsed_url.scheme!r}"
            )
        if parsed_url.username or parsed_url.password:
            raise ValueError(
                f"credentials are not allowed in source URL for {source['id']!r}"
            )
        source["_report_url"] = urlunparse(parsed_url._replace(query="", fragment=""))
        seen.add(source["id"])
        validated.append(source)
    return validated


def _fetch(url: str, timeout: float) -> tuple[bytes, str]:
    parsed = urlparse(url)
    fetch_url = (
        urlunparse(parsed._replace(query="", fragment=""))
        if parsed.scheme == "file"
        else url
    )
    request = urllib.request.Request(
        fetch_url, headers={"User-Agent": "CivicWatch/0.1 (+open-source-monitor)"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        content_type = response.headers.get_content_type()
        body = response.read(MAX_DOWNLOAD_BYTES + 1)
    if len(body) > MAX_DOWNLOAD_BYTES:
        raise ValueError(f"response exceeds {MAX_DOWNLOAD_BYTES} bytes")
    return body, content_type


def _json_shape(value: Any, path: str = "$") -> dict[str, str]:
    shape = {path: "null" if value is None else type(value).__name__}
    if isinstance(value, dict):
        for key, child in sorted(value.items()):
            shape.update(_json_shape(child, f"{path}.{key}"))
    elif isinstance(value, list) and value:
        shape.update(_json_shape(value[0], f"{path}[]"))
    return shape


def _snapshot(source: dict[str, Any], timeout: float = 20.0) -> dict[str, Any]:
    if timeout <= 0:
        raise ValueError("timeout must be greater than zero")
    body, content_type = _fetch(source["url"], timeout)
    declared_format = str(source.get("format", "auto")).lower()
    text = body.decode(source.get("encoding", "utf-8"), errors="replace")
    detected_format = declared_format
    schema: dict[str, str] = {}
    columns: list[str] = []

    if declared_format == "auto":
        if "json" in content_type or text.lstrip().startswith(("{", "[")):
            detected_format = "json"
        elif "csv" in content_type or "," in text.partition("\n")[0]:
            detected_format = "csv"
        else:
            detected_format = "text"

    if detected_format == "json":
        schema = _json_shape(json.loads(text))
    elif detected_format in {"csv", "tsv"}:
        reader = csv.reader(
            io.StringIO(text), delimiter="\t" if detected_format == "tsv" else ","
        )
        columns = next(reader, [])

    return {
        "source_id": source["id"],
        "url": source.get("_report_url", source["url"]),
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "sha256": hashlib.sha256(body).hexdigest(),
        "size_bytes": len(body),
        "content_type": content_type,
        "format": detected_format,
        "json_shape": schema,
        "columns": columns,
    }


def diff_snapshots(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """Classify structural changes between two snapshots."""
    breaking: list[str] = []
    compatible: list[str] = []
    informational: list[str] = []

    if previous.get("format") != current.get("format"):
        breaking.append(
            f"format changed: {previous.get('format')} -> {current.get('format')}"
        )

    old_shape = previous.get("json_shape", {})
    new_shape = current.get("json_shape", {})
    for path in sorted(old_shape.keys() - new_shape.keys()):
        breaking.append(f"JSON path removed: {path}")
    for path in sorted(new_shape.keys() - old_shape.keys()):
        compatible.append(f"JSON path added: {path}")
    for path in sorted(old_shape.keys() & new_shape.keys()):
        if old_shape[path] != new_shape[path]:
            breaking.append(
                f"JSON type changed at {path}: {old_shape[path]} -> {new_shape[path]}"
            )

    old_columns = set(previous.get("columns", []))
    new_columns = set(current.get("columns", []))
    breaking.extend(
        f"CSV column removed: {column}" for column in sorted(old_columns - new_columns)
    )
    compatible.extend(
        f"CSV column added: {column}" for column in sorted(new_columns - old_columns)
    )

    content_changed = previous.get("sha256") != current.get("sha256")
    if content_changed and not breaking and not compatible:
        informational.append("content changed without a detected structural change")
    return {
        "source_id": current["source_id"],
        "content_changed": content_changed,
        "breaking": breaking,
        "compatible": compatible,
        "informational": informational,
        "changed": content_changed or bool(breaking or compatible),
    }


def create_snapshots(
    sources: list[dict[str, Any]], state_dir: Path, timeout: float = 20.0
) -> list[dict[str, Any]]:
    """Fetch every source and replace its reviewed baseline."""
    state_dir.mkdir(parents=True, exist_ok=True)
    snapshots = []
    for source in sources:
        snapshot = _snapshot(source, timeout)
        (state_dir / f"{source['id']}.json").write_text(
            json.dumps(snapshot, indent=2) + "\n", encoding="utf-8"
        )
        snapshots.append(snapshot)
    return snapshots


def check_registry(
    sources: list[dict[str, Any]],
    state_dir: Path,
    timeout: float = 20.0,
    update: bool = False,
) -> list[dict[str, Any]]:
    """Compare live sources with stored baselines."""
    reports = []
    for source in sources:
        baseline_path = state_dir / f"{source['id']}.json"
        if not baseline_path.exists():
            reports.append(
                {
                    "source_id": source["id"],
                    "changed": True,
                    "error": "baseline missing; run `civicwatch snapshot` first",
                    "error_code": "baseline-missing",
                    "breaking": [],
                    "compatible": [],
                    "informational": [],
                }
            )
            continue
        try:
            previous = json.loads(baseline_path.read_text(encoding="utf-8"))
            current = _snapshot(source, timeout)
            report = diff_snapshots(previous, current)
            if update:
                baseline_path.write_text(
                    json.dumps(current, indent=2) + "\n", encoding="utf-8"
                )
            reports.append(report)
        except (OSError, ValueError, json.JSONDecodeError) as error:
            reports.append(
                {
                    "source_id": source["id"],
                    "changed": True,
                    "error": str(error),
                    "error_code": "collection-error",
                    "breaking": [],
                    "compatible": [],
                    "informational": [],
                }
            )
    return reports
