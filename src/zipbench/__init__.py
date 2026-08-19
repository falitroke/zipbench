"""ZipBench: compression benchmarking toolkit."""

__version__ = "0.1.0"

from .algorithms import Algorithm, all_algorithms
from .benchmark import BenchmarkResult, run_benchmark

__all__ = [
    "Algorithm",
    "all_algorithms",
    "BenchmarkResult",
    "run_benchmark",
    "__version__",
]