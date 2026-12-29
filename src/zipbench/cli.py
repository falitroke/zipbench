"""Command line interface for ZipBench."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .algorithms import all_algorithms, skipped_algorithms
from .benchmark import run_benchmark


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zipbench",
        description="Benchmark compression algorithms on any file set.",
        epilog=(
            "examples:\n"
            "  zipbench ./src\n"
            "  zipbench backup.tar.gz --json results.json\n"
            "  zipbench --algorithm zlib-9 --algorithm rle data.bin\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("paths", nargs="+", help="files or directories to benchmark")
    parser.add_argument(
        "-a",
        "--algorithm",
        action="append",
        dest="algorithms",
        help="restrict to specific algorithms (repeatable)",
    )
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=None,
        help="truncate each file to this many bytes (for quick comparisons)",
    )
    parser.add_argument("--json", metavar="PATH", help="write full results to a JSON file")
    parser.add_argument("--version", action="version", version=f"zipbench {__version__}")
    return parser


def _collect_files(paths: List[str]) -> List[str]:
    found: List[str] = []
    for entry in paths:
        p = Path(entry)
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file():
                    found.append(str(child))
        elif p.is_file():
            found.append(str(p))
        else:
            raise FileNotFoundError(entry)
    return found


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        files = _collect_files(args.paths)
    except FileNotFoundError as exc:
        print(f"zipbench: no such file: {exc.args[0]}", file=sys.stderr)
        return 2

    if not files:
        print("zipbench: nothing to benchmark", file=sys.stderr)
        return 2

    algorithms = None
    skipped = []
    skipped_map = dict(skipped_algorithms())
    if args.algorithms:
        available = {a.name: a for a in all_algorithms()}
        algorithms = []
        for name in args.algorithms:
            if name not in available:
                detail = f" ({skipped_map[name]})" if name in skipped_map else ""
                print(
                    f"zipbench: unknown algorithm {name!r}{detail}; "
                    f"available: {', '.join(sorted(available))}",
                    file=sys.stderr,
                )
                return 2
            algorithms.append(available[name])
    else:
        skipped = [
            {"algorithm": name, "reason": reason}
            for name, reason in skipped_algorithms()
        ]

    result = run_benchmark(
        files,
        algorithms=algorithms,
        max_bytes=args.max_bytes,
        skipped=skipped,
    )
    summary = result.summary()

    header = f"{'algorithm':<14}{'files':>6}{'original':>12}{'compressed':>12}{'ratio':>9}{'cMB/s':>10}{'dMB/s':>10}"
    print(header)
    print("-" * len(header))
    for row in summary:
        print(
            f"{row['algorithm']:<14}"
            f"{row['files']:>6}"
            f"{row['original_bytes']:>12,}"
            f"{row['compressed_bytes']:>12,}"
            f"{row['ratio']:>9.3f}"
            f"{row['avg_compress_mb_s']:>10.1f}"
            f"{row['avg_decompress_mb_s']:>10.1f}"
        )

    for entry in result.skipped:
        print(f"note: skipped {entry['algorithm']} ({entry['reason']})")

    if args.json:
        Path(args.json).write_text(result.to_json(), encoding="utf-8")
        print(f"\nfull results written to {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())