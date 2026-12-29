# ZipBench

[![CI](https://github.com/falitroke/zipbench/actions/workflows/ci.yml/badge.svg)](https://github.com/falitroke/zipbench/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/zipbench)](https://pypi.org/project/zipbench/)
[![Downloads](https://img.shields.io/pypi/dm/zipbench)](https://pypi.org/project/zipbench/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Compare compression algorithms on any file set — ratios, throughput and
lossless verification, in one command.**

ZipBench benchmarks standard-library codecs (zlib, bz2, lzma), two
hand-written codecs (RLE, a mini LZ77), and — when installed — zstd and
brotli. Every result is verified by a full decompress round-trip, so a
"great ratio" never hides a broken codec.

```
$ zipbench ./src
algorithm        files    original  compressed    ratio      cMB/s     dMB/s
----------------------------------------------------------------------------
lzma-9e             12     412,331      118,204    0.287        2.1      48.3
zstd-3              12     412,331      121,808    0.296       84.2     402.1
zlib-9              12     412,331      134,502    0.326      112.6     310.4
lz77-mini           12     412,331      190,117    0.461        3.8      11.2
rle                 12     412,331      301,940    0.732      540.2     980.7
```

## Why ZipBench?

- **Honest measurements** — every compressed blob is decompressed and
  compared byte-for-byte before being counted.
- **Zero required dependencies** — stdlib codecs plus two from-scratch
  implementations (RLE and LZ77) so the benchmark always runs.
- **Optional codecs auto-detected** — on Python 3.14+ the stdlib
  `compression.zstd` joins the comparison automatically; `pip install
  zstandard brotli` adds those too.
- **Scriptable output** — `--json` for full per-file results, table output
  for humans.

## Install

```bash
pip install zipbench          # core
pip install zipbench[zstd]    # optional extras if you want them
```

## Usage

```bash
# benchmark a directory tree
zipbench ./src

# compare specific algorithms on one file
zipbench backup.tar.gz -a zlib-9 -a lzma-9e

# quick pass on huge files
zipbench /var/log --max-bytes 10485760

# machine-readable output
zipbench ./corpus --json results.json
```

### Library use

```python
from zipbench import run_benchmark

result = run_benchmark(["large.log"])
for row in result.summary():
    print(row["algorithm"], round(row["ratio"], 3))
```

## The custom codecs

- **rle** — run-length encoding with a literal escape; useful as a sanity
  baseline and on synthetic data.
- **lz77-mini** — a compact LZ77 with a 32 KB sliding window, byte-pair
  tokens and overlap-safe copy semantics. It exists so the benchmark has a
  codec you can read in ~60 lines.

## Why this exists

Backup and transfer sizing is a recurring argument in infrastructure work:
how much does compression actually buy you on *your* data, at *your* speed?
Published benchmarks rarely match real workloads, and most of them hide the
code. This harness ships the codecs in the open — including two I wrote by
hand so the results are reproducible without installing anything — so you can
re-run it on your own corpora and trust the numbers.

## Walkthrough: Comparing codecs on a real directory

Here is an end-to-end example benchmarking ZipBench's own `src/` Python files:

1. **Run all available codecs on a directory:**

   ```bash
   zipbench ./src
   ```

   ```text
   algorithm      files    original  compressed    ratio     cMB/s     dMB/s
   -------------------------------------------------------------------------
   zlib-9             5      14,582       4,807    0.330      18.5     136.6
   bz2-9              5      14,582       5,076    0.348       4.8      19.3
   lzma-9e            5      14,582       5,196    0.356       0.2       1.2
   lz77-mini          5      14,582       7,775    0.533       0.0       5.7
   rle                5      14,582      33,418    2.292       1.6       2.5
   ```

   Notice how `zlib-9` gives the smallest output (`0.330` ratio) with fast decompression on small source files, while `rle` actually expands prose/code (`2.292` ratio). Every entry is decompressed and checked byte-for-byte before its throughput is recorded.

2. **Narrow the comparison and export per-file JSON metrics:**

   ```bash
   zipbench ./src -a zlib-9 -a lzma-9e -a rle --json results.json
   ```

   Each entry in `results.json` records `path`, `algorithm`, `original_bytes`, `compressed_bytes`, `ratio`, `compress_mb_s`, `decompress_mb_s`, and `verified`. Add `--max-bytes 1048576` when sampling very large files before running a full benchmark.

## About

Maintained by Rafael Fuentes — infrastructure and security engineer with 21+
years in critical systems.

- Blog: https://falifuentes.com
- LinkedIn: https://linkedin.com/in/rafaelfuente

## License

MIT