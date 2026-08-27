"""Command-line interface for CivicWatch."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import check_registry, create_snapshots, load_registry


def positive_float(value: str) -> float:
    parsed = float(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("0보다 큰 값을 입력하세요")
    return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="공공데이터 출처의 구조와 내용 변경을 감시합니다."
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("snapshot", "check"):
        child = subparsers.add_parser(command)
        child.add_argument("registry", type=Path)
        child.add_argument("--state-dir", type=Path, default=Path("snapshots"))
        child.add_argument("--timeout", type=positive_float, default=20.0)
    check = subparsers.choices["check"]
    check.add_argument("--report", type=Path)
    check.add_argument(
        "--update",
        action="store_true",
        help="Accept current responses as the new baseline",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        sources = load_registry(args.registry)
        if args.command == "snapshot":
            snapshots = create_snapshots(sources, args.state_dir, args.timeout)
            print(f"{args.state_dir}에 기준 스냅샷 {len(snapshots)}개를 생성했습니다.")
            return 0
        reports = check_registry(sources, args.state_dir, args.timeout, args.update)
    except (OSError, TypeError, ValueError) as error:
        print(f"civicwatch: {error}", file=sys.stderr)
        return 2

    rendered = json.dumps({"reports": reports}, ensure_ascii=False, indent=2)
    try:
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(rendered + "\n", encoding="utf-8")
        print(rendered)
    except OSError as error:
        print(f"civicwatch: {error}", file=sys.stderr)
        return 2
    if any(report.get("error_code") == "collection-error" for report in reports):
        return 2
    return 1 if any(report["changed"] for report in reports) else 0


if __name__ == "__main__":
    raise SystemExit(main())
