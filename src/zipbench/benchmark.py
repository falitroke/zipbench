"""Benchmark orchestration: compress, decompress, verify, measure."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Sequence

from .algorithms import Algorithm, all_algorithms


@dataclass(frozen=True)
class FileResult:
    path: str
    algorithm: str
    original_bytes: int
    compressed_bytes: int
    ratio: float  # compressed / original
    compress_mb_s: float
    decompress_mb_s: float
    verified: bool


@dataclass(frozen=True)
class BenchmarkResult:
    results: List[FileResult] = field(default_factory=list)
    skipped: List[dict] = field(default_factory=list)

    def by_algorithm(self) -> dict:
        grouped = {}
        for r in self.results:
            grouped.setdefault(r.algorithm, []).append(r)
        return grouped

    def summary(self) -> List[dict]:
        """Aggregate per-algorithm stats across all files."""
        out = []
        for name, rows in sorted(self.by_algorithm().items()):
            orig = sum(r.original_bytes for r in rows)
            comp = sum(r.compressed_bytes for r in rows)
            out.append(
                {
                    "algorithm": name,
                    "files": len(rows),
                    "original_bytes": orig,
                    "compressed_bytes": comp,
                    "ratio": comp / orig if orig else 0.0,
                    "avg_compress_mb_s": sum(r.compress_mb_s for r in rows) / len(rows),
                    "avg_decompress_mb_s": sum(r.decompress_mb_s for r in rows) / len(rows),
                    "all_verified": all(r.verified for r in rows),
                }
            )
        out.sort(key=lambda row: row["ratio"])
        return out

    def to_json(self) -> str:
        return json.dumps(
            {
                "tool": "zipbench",
                "files": [
                    r.__dict__ for r in sorted(self.results, key=lambda r: (r.path, r.ratio))
                ],
                "summary": self.summary(),
                "skipped": list(self.skipped),
            },
            indent=2,
        )


def _time_call(fn, data: bytes):
    start = time.perf_counter()
    out = fn(data)
    elapsed = time.perf_counter() - start
    return out, max(elapsed, 1e-9)


def benchmark_file(
    data: bytes,
    path: str,
    algorithms: Optional[Sequence[Algorithm]] = None,
    max_bytes: Optional[int] = None,
) -> List[FileResult]:
    """Run every algorithm over ``data``, verifying lossless round-trips."""
    if max_bytes is not None and len(data) > max_bytes:
        data = data[:max_bytes]
    if not data:
        return []
    algos = list(algorithms) if algorithms is not None else all_algorithms()
    results: List[FileResult] = []
    size_mb = len(data) / (1024 * 1024)

    for algo in algos:
        try:
            compressed, c_elapsed = _time_call(algo.compress, data)
            decompressed, d_elapsed = _time_call(algo.decompress, compressed)
            verified = decompressed == data
        except Exception:
            continue
        results.append(
            FileResult(
                path=path,
                algorithm=algo.name,
                original_bytes=len(data),
                compressed_bytes=len(compressed),
                ratio=len(compressed) / len(data),
                compress_mb_s=size_mb / c_elapsed,
                decompress_mb_s=size_mb / d_elapsed,
                verified=verified,
            )
        )
    return results


def run_benchmark(
    paths: Sequence[str],
    algorithms: Optional[Sequence[Algorithm]] = None,
    max_bytes: Optional[int] = None,
    skipped: Optional[Sequence[dict]] = None,
) -> BenchmarkResult:
    """Benchmark a list of file paths; raises on missing files."""
    all_results: List[FileResult] = []
    for path in paths:
        p = Path(path)
        if not p.is_file():
            raise FileNotFoundError(path)
        data = p.read_bytes()
        all_results.extend(benchmark_file(data, str(p), algorithms, max_bytes))
    return BenchmarkResult(results=all_results, skipped=list(skipped or []))