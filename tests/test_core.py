import json
import tempfile
import unittest
from pathlib import Path

from civicwatch.cli import main
from civicwatch.core import (
    check_registry,
    create_snapshots,
    diff_snapshots,
    load_registry,
)


class CivicWatchTests(unittest.TestCase):
    def test_classifies_json_schema_changes(self):
        previous = {
            "source_id": "sample",
            "format": "json",
            "sha256": "old",
            "json_shape": {"$": "dict", "$.id": "int", "$.name": "str"},
            "columns": [],
        }
        current = {
            "source_id": "sample",
            "format": "json",
            "sha256": "new",
            "json_shape": {"$": "dict", "$.id": "str", "$.city": "str"},
            "columns": [],
        }
        report = diff_snapshots(previous, current)
        self.assertIn("JSON path removed: $.name", report["breaking"])
        self.assertIn("JSON type changed at $.id: int -> str", report["breaking"])
        self.assertIn("JSON path added: $.city", report["compatible"])

    def test_snapshot_then_check_local_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data = root / "data.json"
            data.write_text(json.dumps({"id": 1, "name": "Seoul"}), encoding="utf-8")
            registry = root / "sources.yml"
            registry.write_text(
                f"sources:\n  - id: city\n    url: {data.as_uri()}\n    format: json\n",
                encoding="utf-8",
            )
            sources = load_registry(registry)
            state = root / "snapshots"
            create_snapshots(sources, state)
            self.assertFalse(check_registry(sources, state)[0]["changed"])
            data.write_text(
                json.dumps({"id": "1", "district": "Jongno"}), encoding="utf-8"
            )
            report = check_registry(sources, state)[0]
            self.assertTrue(report["changed"])
            self.assertTrue(report["breaking"])

    def test_cli_reports_missing_baseline(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data = root / "data.csv"
            data.write_text("id,name\n1,a\n", encoding="utf-8")
            registry = root / "sources.yml"
            registry.write_text(
                f"sources:\n  - id: sample\n    url: {data.as_uri()}\n",
                encoding="utf-8",
            )
            self.assertEqual(
                1, main(["check", str(registry), "--state-dir", str(root / "missing")])
            )

    def test_resolves_relative_files_and_reports_collection_errors(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data = root / "data.json"
            data.write_text('{"id": 1}', encoding="utf-8")
            registry = root / "sources.yml"
            registry.write_text(
                "sources:\n  - id: local\n    url: data.json\n", encoding="utf-8"
            )
            sources = load_registry(registry)
            self.assertEqual(data.resolve().as_uri(), sources[0]["url"])
            state = root / "state"
            create_snapshots(sources, state)
            data.unlink()
            self.assertEqual(
                2, main(["check", str(registry), "--state-dir", str(state)])
            )

    def test_snapshot_does_not_persist_url_queries(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data = root / "data.json"
            data.write_text('{"id": 1}', encoding="utf-8")
            registry = root / "sources.yml"
            registry.write_text(
                f"sources:\n  - id: local\n    url: '{data.as_uri()}?token=secret'\n",
                encoding="utf-8",
            )
            snapshot = create_snapshots(load_registry(registry), root / "state")[0]
            self.assertNotIn("token=secret", snapshot["url"])


if __name__ == "__main__":
    unittest.main()
