"""Round-trip tests for every built-in algorithm."""

import os

import pytest

from zipbench.algorithms import all_algorithms, get_algorithm

DATASETS = [
    b"",
    b"a",
    b"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    os.urandom(4096),
    b"The quick brown fox jumps over the lazy dog. " * 50,
    bytes(range(256)) * 8,
]


@pytest.mark.parametrize("algo", all_algorithms(), ids=lambda a: a.name)
@pytest.mark.parametrize("data", DATASETS, ids=lambda d: f"{len(d)}b")
def test_roundtrip(algo, data):
    compressed = algo.compress(data)
    decompressed = algo.decompress(compressed)
    assert decompressed == data


def test_compresses_repetitive_data():
    algo = get_algorithm("zlib-9")
    data = b"x" * 100_000
    assert len(algo.compress(data)) < len(data) / 10


def test_unknown_algorithm_raises():
    with pytest.raises(KeyError):
        get_algorithm("nope-9000")


def test_all_algorithms_sorted_names_unique():
    names = [a.name for a in all_algorithms()]
    assert len(names) == len(set(names))