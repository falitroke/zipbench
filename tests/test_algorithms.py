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


def test_stdlib_zstd_detected_and_preferred(monkeypatch):
    import types
    import zlib

    import zipbench.algorithms as algos_mod

    fake_zstd = types.SimpleNamespace(
        compress=lambda data, level=3: zlib.compress(data, level),
        decompress=lambda data: zlib.decompress(data),
    )

    class _FakeThirdParty:
        def compress(self, data):
            raise AssertionError("third-party zstandard should not be used when stdlib zstd exists")

        def decompress(self, data):
            raise AssertionError("third-party zstandard should not be used when stdlib zstd exists")

    fake_third_party = types.SimpleNamespace(
        ZstdCompressor=lambda level=3: _FakeThirdParty(),
        ZstdDecompressor=lambda: _FakeThirdParty(),
    )

    monkeypatch.setattr(algos_mod, "_stdlib_zstd", fake_zstd)
    monkeypatch.setattr(algos_mod, "_zstd", fake_third_party)

    algos = algos_mod.all_algorithms()
    zstd_algos = [a for a in algos if a.name == "zstd-3"]
    assert len(zstd_algos) == 1
    assert zstd_algos[0].category == "lossless-stdlib"
    payload = b"hello zstd " * 20
    assert zstd_algos[0].decompress(zstd_algos[0].compress(payload)) == payload
    assert algos_mod.skipped_algorithms() == []


def test_zstd_skipped_when_unavailable(monkeypatch):
    import zipbench.algorithms as algos_mod

    monkeypatch.setattr(algos_mod, "_stdlib_zstd", None)
    monkeypatch.setattr(algos_mod, "_zstd", None)

    assert all(a.name != "zstd-3" for a in algos_mod.all_algorithms())
    skipped = algos_mod.skipped_algorithms()
    assert len(skipped) == 1
    assert skipped[0][0] == "zstd-3"
    assert "compression.zstd" in skipped[0][1]
    with pytest.raises(KeyError, match="compression.zstd"):
        algos_mod.get_algorithm("zstd-3")