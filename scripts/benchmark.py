#!/usr/bin/env python3
"""
Bloom Filter vs Direct Query Performance Benchmark

This script compares the performance of:
1. Direct SSTable lookup (baseline)
2. Bloom Filter optimized lookup

The benchmark measures evaluation metrics:
- I/O Performance: BlocksRead/query, I/O saved %
- Latency: p50 (median), p95 (95th percentile)
- Memory Efficiency: Bloom filter memory usage, False Positive Rate (FPR)
- Distribution Models: Uniform distribution
"""
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from benchmark import BenchmarkRunner, BenchmarkReporter
from benchmark.suite import BenchmarkConfig
from config.config import QueryConfig, get_benchmark_total_queries

# Define file paths
project_root = Path(__file__).resolve().parent.parent
sst_file = project_root / "result" / "sample.sst"
bf_file = project_root / "result" / "sample.sst.bf"


def main():
    # Initialize benchmark components
    runner = BenchmarkRunner()
    reporter = BenchmarkReporter()

    if not sst_file.exists() or not bf_file.exists():
        print("Sample data not found. Generating...")
        try:
            from storage.create_sample_sst import create_sample_sstable
            create_sample_sstable(str(project_root / "result"))
        except ImportError:
            import sys
            if str(project_root / "src") not in sys.path:
                sys.path.insert(0, str(project_root / "src"))
            from storage.create_sample_sst import create_sample_sstable
            create_sample_sstable(str(project_root / "result"))

    try:
        # Run benchmark
        print(f"Running benchmark ({get_benchmark_total_queries()} queries)...")

        # Explicit configuration
        config = BenchmarkConfig(
            sst_file=str(sst_file),
            bf_file=str(bf_file),
            positive_queries=QueryConfig.BENCHMARK_POSITIVE_QUERIES,
            negative_queries=QueryConfig.BENCHMARK_NEGATIVE_QUERIES,
            simulate_io=QueryConfig.SIMULATE_IO,
            warmup_queries=QueryConfig.BENCHMARK_WARMUP_QUERIES,
        )

        results = runner.run_custom_benchmark(config)

        # Show comprehensive results
        if "direct" in results and "bloom_filter" in results:
            direct_time = results["direct"].total_time_ms
            bf_time = results["bloom_filter"].total_time_ms
            direct_blocks = results["direct"].total_blocks_read
            bf_blocks = results["bloom_filter"].total_blocks_read

            speedup = direct_time / bf_time if bf_time > 0 else 0
            io_reduction = (
                ((direct_blocks - bf_blocks) / direct_blocks * 100) if direct_blocks > 0 else 0
            )

            print(f"\n{'='*60}")
            print("BENCHMARK RESULTS")
            print(f"{'='*60}")
            print(f"\nPerformance:")
            print(f"  Direct Query: {direct_time:.0f}ms, {direct_blocks:,} blocks")
            print(f"  Bloom Filter: {bf_time:.0f}ms, {bf_blocks:,} blocks")
            print(f"  Speedup: {speedup:.2f}x")
            print(f"  I/O Reduction: {io_reduction:.1f}%")

            # Enhanced metrics from existing reporter
            bf_breakdown = reporter._get_query_breakdown(results["bloom_filter"])
            direct_breakdown = reporter._get_query_breakdown(results["direct"])

            print(f"\nQuery Breakdown (Bloom Filter):")
            print(f"  TP (found): {bf_breakdown['true_positives']} / {config.positive_queries}")
            print(f"  FN (missed): {bf_breakdown['false_negatives']}")
            print(
                f"  TN (correct reject): {bf_breakdown['true_negatives']} / {config.negative_queries}"
            )
            print(f"  FP (false alarm): {bf_breakdown['false_positives']}")

            accuracy = (
                (bf_breakdown["true_positives"] + bf_breakdown["true_negatives"])
                / (config.positive_queries + config.negative_queries)
                * 100
            )
            print(f"  Accuracy: {accuracy:.2f}%")

            # Throughput
            total_queries = config.positive_queries + config.negative_queries
            direct_qps = (total_queries / direct_time * 1000) if direct_time > 0 else 0
            bf_qps = (total_queries / bf_time * 1000) if bf_time > 0 else 0

            print(f"\nThroughput:")
            print(f"  Direct: {direct_qps:,.0f} QPS")
            print(f"  Bloom Filter: {bf_qps:,.0f} QPS")
            print(f"{'='*60}")

        # Save JSON report only
        json_report = reporter.save_json_results(results)
        print(f"\nFull report saved: {json_report}")

    except Exception as e:
        print(f"Benchmark failed: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
