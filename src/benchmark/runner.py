"""Benchmark Runner for executing performance tests"""

import os
import time
from typing import Dict, List
from .suite import BenchmarkSuite, BenchmarkConfig, BenchmarkResults


class BenchmarkRunner:
    """Runs benchmark suites and manages test execution"""

    def __init__(self):
        self.results_history = []

    def run_standard_benchmark(self, sst_file: str, bf_file: str) -> Dict[str, BenchmarkResults]:
        """Run standard benchmark with default configuration"""

        # Verify files exist
        if not os.path.exists(sst_file):
            raise FileNotFoundError(f"SSTable file not found: {sst_file}")
        if not os.path.exists(bf_file):
            raise FileNotFoundError(f"Bloom Filter file not found: {bf_file}")

        config = BenchmarkConfig(
            sst_file=sst_file,
            bf_file=bf_file,
            positive_queries=300,
            negative_queries=700,
            simulate_io=True,
            warmup_queries=50,
        )

        suite = BenchmarkSuite(config)
        results = suite.run_all_benchmarks()

        # Save to history
        self.results_history.append(
            {"timestamp": time.perf_counter(), "config": config, "results": results}
        )

        return results

    def run_custom_benchmark(self, config: BenchmarkConfig) -> Dict[str, BenchmarkResults]:
        """Run benchmark with custom configuration"""
        suite = BenchmarkSuite(config)
        results = suite.run_all_benchmarks()

        self.results_history.append(
            {"timestamp": time.perf_counter(), "config": config, "results": results}
        )

        return results

    def get_results_history(self) -> List[Dict]:
        """Get history of all benchmark runs"""
        return self.results_history.copy()

    def clear_history(self) -> None:
        """Clear benchmark results history"""
        self.results_history.clear()
