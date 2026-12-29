"""CLI smoke tests."""

import json

import pytest

from zipbench import __version__
from zipbench.cli import main


def test_benchmark_directory(tmp_path, capsys):
    (tmp_path / "one.txt").write_bytes(b"hello world " * 300)
    (tmp_path / "two.log").write_bytes(b"log line\n" * 300)
    assert main([str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "zlib-9" in out
    assert "ratio" in out


def test_benchmark_single_file_json(tmp_path, capsys):
    f = tmp_path / "data.bin"
    f.write_bytes(b"cli json " * 200)
    out_json = tmp_path / "out.json"
    assert main([str(f), "--json", str(out_json)]) == 0
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["tool"] == "zipbench"


def test_missing_path(tmp_path, capsys):
    code = main([str(tmp_path / "nope")])
    assert code == 2
    assert "no such file" in capsys.readouterr().err


def test_unknown_algorithm(tmp_path, capsys):
    f = tmp_path / "a.txt"
    f.write_bytes(b"x" * 100)
    code = main([str(f), "-a", "fakezip"])
    assert code == 2
    assert "unknown algorithm" in capsys.readouterr().err


def test_algorithm_filter(tmp_path, capsys):
    f = tmp_path / "a.txt"
    f.write_bytes(b"filtered " * 100)
    assert main([str(f), "-a", "rle", "-a", "zlib-9"]) == 0
    out = capsys.readouterr().out
    assert "rle" in out
    assert "lzma-9e" not in out


def test_max_bytes(tmp_path, capsys):
    f = tmp_path / "big.txt"
    f.write_bytes(b"truncate me " * 10_000)
    assert main([str(f), "--max-bytes", "500"]) == 0
    payload = None
    # rerun with json to inspect truncation
    out_json = tmp_path / "o.json"
    main([str(f), "--max-bytes", "500", "--json", str(out_json)])
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert all(r["original_bytes"] == 500 for r in payload["files"])


def test_cli_reports_skipped_zstd_when_unavailable(tmp_path, capsys, monkeypatch):
    import zipbench.algorithms as algos_mod

    monkeypatch.setattr(algos_mod, "_stdlib_zstd", None)
    monkeypatch.setattr(algos_mod, "_zstd", None)

    f = tmp_path / "data.bin"
    f.write_bytes(b"zstd skip check " * 100)
    out_json = tmp_path / "out.json"
    assert main([str(f), "--json", str(out_json)]) == 0
    out = capsys.readouterr().out
    assert "note: skipped zstd-3" in out
    assert "compression.zstd" in out

    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["skipped"]
    assert payload["skipped"][0]["algorithm"] == "zstd-3"


def test_cli_explicit_unavailable_zstd_explains_reason(tmp_path, capsys, monkeypatch):
    import zipbench.algorithms as algos_mod

    monkeypatch.setattr(algos_mod, "_stdlib_zstd", None)
    monkeypatch.setattr(algos_mod, "_zstd", None)

    f = tmp_path / "a.txt"
    f.write_bytes(b"x" * 100)
    code = main([str(f), "-a", "zstd-3"])
    assert code == 2
    err = capsys.readouterr().err
    assert "unknown algorithm 'zstd-3'" in err
    assert "compression.zstd" in err


def test_cli_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_cli_help(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    assert "zipbench" in capsys.readouterr().out
