"""Tests for the benchmark orchestration."""

import json

from zipbench.algorithms import all_algorithms
from zipbench.benchmark import benchmark_file, run_benchmark

DATA = b"benchmark me, compress me well. " * 200


def test_benchmark_file_covers_every_algorithm():
    results = benchmark_file(DATA, "synthetic")
    names = {r.algorithm for r in results}
    expected = {a.name for a in all_algorithms()}
    assert names == expected


def test_benchmark_file_all_verified():
    results = benchmark_file(DATA, "synthetic")
    assert all(r.verified for r in results)


def test_benchmark_file_respects_max_bytes():
    results = benchmark_file(DATA, "synthetic", max_bytes=100)
    assert all(r.original_bytes == 100 for r in results)


def test_benchmark_file_empty_data():
    assert benchmark_file(b"", "empty") == []


def test_run_benchmark(tmp_path):
    f1 = tmp_path / "a.txt"
    f1.write_bytes(b"repetitive " * 500)
    f2 = tmp_path / "b.bin"
    f2.write_bytes(bytes(range(256)) * 4)
    result = run_benchmark([str(f1), str(f2)])
    assert len(result.by_algorithm()) > 0
    assert all(r.verified for r in result.results)


def test_run_benchmark_missing_file(tmp_path):
    try:
        run_benchmark([str(tmp_path / "ghost.txt")])
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("expected FileNotFoundError")


def test_summary_sorted_by_ratio():
    f = __import__("pathlib").Path(__file__).parent
    import tempfile
    import os

    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "data.bin")
        with open(p, "wb") as fh:
            fh.write(b"summary ordering check " * 300)
        result = run_benchmark([p])
        summary = result.summary()
        ratios = [row["ratio"] for row in summary]
        assert ratios == sorted(ratios)


def test_to_json_roundtrip():
    f = __import__("pathlib").Path(__file__).parent
    import tempfile
    import os

    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "data.bin")
        with open(p, "wb") as fh:
            fh.write(b"json output " * 300)
        result = run_benchmark([p])
        payload = json.loads(result.to_json())
        assert payload["tool"] == "zipbench"
        assert payload["summary"]
        assert payload["files"]