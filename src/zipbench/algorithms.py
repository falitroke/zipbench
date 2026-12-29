"""Compression algorithm adapters.

Each adapter wraps one codec with a uniform ``(compress, decompress)``
interface. Adapters cover the standard library codecs plus two hand-written
implementations (RLE and LZ77-style) so results are comparable even on
minimal Python installs.

Optional stdlib ``compression.zstd`` (Python 3.14+) and third-party codecs
(``zstandard``, ``brotli``) are auto-detected when available and skipped
otherwise.
"""

from __future__ import annotations

import bz2
import lzma
import zlib
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

try:  # stdlib in Python 3.14+
    from compression import zstd as _stdlib_zstd  # type: ignore
except ImportError:  # pragma: no cover
    _stdlib_zstd = None

try:  # optional third-party
    import zstandard as _zstd  # type: ignore
except ImportError:  # pragma: no cover
    _zstd = None

try:  # optional third-party
    import brotli as _brotli  # type: ignore
except ImportError:  # pragma: no cover
    _brotli = None


@dataclass(frozen=True)
class Algorithm:
    name: str
    category: str  # "lossless-stdlib" | "lossless-custom" | "lossless-third-party"
    compress: Callable[[bytes], bytes]
    decompress: Callable[[bytes], bytes]
    needs_level: bool = False


# ------------------------------------------------------------------ stdlib


def _zlib_compress(data: bytes) -> bytes:
    return zlib.compress(data, 9)


def _zlib_decompress(data: bytes) -> bytes:
    return zlib.decompress(data)


def _bz2_compress(data: bytes) -> bytes:
    return bz2.compress(data, 9)


def _bz2_decompress(data: bytes) -> bytes:
    return bz2.decompress(data)


def _lzma_compress(data: bytes) -> bytes:
    return lzma.compress(data, preset=9 | lzma.PRESET_EXTREME)


def _lzma_decompress(data: bytes) -> bytes:
    return lzma.decompress(data)


STDLIB_ALGORITHMS = (
    Algorithm("zlib-9", "lossless-stdlib", _zlib_compress, _zlib_decompress),
    Algorithm("bz2-9", "lossless-stdlib", _bz2_compress, _bz2_decompress),
    Algorithm("lzma-9e", "lossless-stdlib", _lzma_compress, _lzma_decompress),
)


# ------------------------------------------------------------------ custom


class _Rle:
    """Trivial run-length encoder, useful as a baseline on synthetic data."""

    @staticmethod
    def compress(data: bytes) -> bytes:
        out = bytearray()
        i = 0
        n = len(data)
        while i < n:
            run = 1
            while i + run < n and data[i + run] == data[i] and run < 255:
                run += 1
            if run >= 4:
                out.append(data[i])
                out.append(run)
                i += run
            else:
                # literal escape
                out.append(0x00)
                out.append(run)
                for _ in range(run):
                    out.append(data[i])
                    i += 1
        return bytes(out)

    @staticmethod
    def decompress(data: bytes) -> bytes:
        out = bytearray()
        i = 0
        while i < len(data):
            byte = data[i]
            count = data[i + 1]
            i += 2
            if byte == 0x00:
                out.extend(data[i : i + count])
                i += count
            else:
                out.extend(bytes([byte]) * count)
        return bytes(out)


class _Lz:
    """Mini LZ77 with a 32KB sliding window.

    Token stream format:
      - ``0x00 <count> <count literal bytes>``  (literal run)
      - ``<len 1-255> <dist_lo> <dist_hi>``     (match: copy len bytes from dist back)
    """

    WINDOW = 32768
    MIN_MATCH = 3
    MAX_MATCH = 255  # match length travels in a single byte

    @classmethod
    def compress(cls, data: bytes) -> bytes:
        n = len(data)
        out = bytearray()
        literals = bytearray()
        pos = 0

        def flush_literals() -> None:
            i = 0
            while i < len(literals):
                chunk = literals[i : i + 255]
                out.append(0x00)
                out.append(len(chunk))
                out.extend(chunk)
                i += 255
            literals.clear()

        while pos < n:
            best_len = 0
            best_dist = 0
            if pos > 0:
                window_start = max(0, pos - cls.WINDOW)
                search = data[window_start:pos]
                max_len = min(cls.MAX_MATCH, n - pos)
                for length in range(max_len, cls.MIN_MATCH - 1, -1):
                    idx = search.rfind(data[pos : pos + length])
                    if idx != -1:
                        best_len = length
                        best_dist = len(search) - idx
                        break
            if best_len >= cls.MIN_MATCH:
                flush_literals()
                out.append(best_len)
                out.append(best_dist & 0xFF)
                out.append((best_dist >> 8) & 0xFF)
                pos += best_len
            else:
                literals.append(data[pos])
                pos += 1
        flush_literals()
        return bytes(out)

    @classmethod
    def decompress(cls, data: bytes) -> bytes:
        out = bytearray()
        i = 0
        n = len(data)
        while i < n:
            control = data[i]
            i += 1
            if control == 0x00:
                count = data[i]
                i += 1
                out.extend(data[i : i + count])
                i += count
            else:
                length = control
                dist = data[i] | (data[i + 1] << 8)
                i += 2
                start = len(out) - dist
                for k in range(length):
                    out.append(out[start + k])
        return bytes(out)


CUSTOM_ALGORITHMS = (
    Algorithm("rle", "lossless-custom", _Rle.compress, _Rle.decompress),
    Algorithm("lz77-mini", "lossless-custom", _Lz.compress, _Lz.decompress),
)


# ----------------------------------------------------------------- optional

_ZSTD_SKIP_REASON = (
    "requires Python 3.14+ (compression.zstd) or optional package zstandard"
)


def _stdlib_zstd_compress(data: bytes) -> bytes:
    return _stdlib_zstd.compress(data, level=3)


def _stdlib_zstd_decompress(data: bytes) -> bytes:
    return _stdlib_zstd.decompress(data)


def _optional_algorithms() -> List[Algorithm]:
    algos: List[Algorithm] = []
    if _stdlib_zstd is not None:
        algos.append(
            Algorithm(
                "zstd-3",
                "lossless-stdlib",
                _stdlib_zstd_compress,
                _stdlib_zstd_decompress,
            )
        )
    elif _zstd is not None:
        algos.append(
            Algorithm(
                "zstd-3",
                "lossless-third-party",
                _zstd.ZstdCompressor(level=3).compress,
                _zstd.ZstdDecompressor().decompress,
            )
        )
    if _brotli is not None:
        algos.append(
            Algorithm(
                "brotli-q4",
                "lossless-third-party",
                _brotli.compress,
                _brotli.decompress,
            )
        )
    return algos


def skipped_algorithms() -> List[Tuple[str, str]]:
    """Optional codecs that are unavailable in the current Python environment."""
    skipped: List[Tuple[str, str]] = []
    if _stdlib_zstd is None and _zstd is None:
        skipped.append(("zstd-3", _ZSTD_SKIP_REASON))
    return skipped


def all_algorithms() -> List[Algorithm]:
    """Every available algorithm, sorted deterministically."""
    return [*STDLIB_ALGORITHMS, *CUSTOM_ALGORITHMS, *_optional_algorithms()]


def get_algorithm(name: str) -> Algorithm:
    for algo in all_algorithms():
        if algo.name == name:
            return algo
    reasons = dict(skipped_algorithms())
    detail = f" ({reasons[name]})" if name in reasons else ""
    raise KeyError(
        f"unknown algorithm {name!r}{detail}; available: {[a.name for a in all_algorithms()]}"
    )