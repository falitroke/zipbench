# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-08-19

First usable release.

### Added

- Compression benchmark harness measuring ratio, throughput and decode
  verification across corpora
- Codec adapters for the standard library (`zlib`, `bz2`, `lzma`) plus
  automatic detection of `zstandard` and `brotli` when installed
- Hand-written RLE and LZ77 codecs so benchmarks run with zero third-party
  dependencies
- Command line interface with table output and JSON export