"""Command-line interface for CivicWatch."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import check_registry, create_snapshots, load_registry


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Watch public data sources for structural changes.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("snapshot", "check"):
        child = subparsers.add_parser(command)
        child.add_argument("registry", type=Path)
        child.add_argument("--state-dir", type=Path, default=Path("snapshots"))
        child.add_argument("--timeout", type=float, default=20.0)
    check = subparsers.choices["check"]
    check.add_argument("--report", type=Path)
    check.add_argument("--update", action="store_true", help="Accept current responses as the new baseline")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        sources = load_registry(args.registry)
        if args.command == "snapshot":
            snapshots = create_snapshots(sources, args.state_dir, args.timeout)
            print(f"Created {len(snapshots)} snapshot(s) in {args.state_dir}")
            return 0
        reports = check_registry(sources, args.state_dir, args.timeout, args.update)
    except (OSError, ValueError) as error:
        print(f"civicwatch: {error}", file=sys.stderr)
        return 2

    rendered = json.dumps({"reports": reports}, ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 1 if any(report["changed"] for report in reports) else 0


if __name__ == "__main__":
    raise SystemExit(main())

