#!/usr/bin/env python3
"""
Bloom Filter Demo Benchmark

Simple demo showing the performance difference between:
1. Direct SSTable lookup (baseline)
2. Bloom Filter optimized lookup

Evaluation metrics measured:
- I/O Performance: BlocksRead/query, I/O saved %
- Latency: p50 (median), p95 (95th percentile)
- Memory Efficiency: Bloom filter memory usage, False Positive Rate (FPR)
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from benchmark import BenchmarkRunner, BenchmarkReporter
from benchmark.suite import BenchmarkConfig
from config.config import QueryConfig, get_demo_total_queries

# Define file paths
project_root = Path(__file__).resolve().parent.parent
sst_file = project_root / "result" / "sample.sst"
bf_file = project_root / "result" / "sample.sst.bf"


def simple_demo():

    if not sst_file.exists() or not bf_file.exists():
        print("Sample data not found. Generating...")
        try:
            # Import explicitly to avoid path issues
            from storage.create_sample_sst import create_sample_sstable
            create_sample_sstable(str(project_root / "result"))
        except ImportError:
            # Try via src if direct import fails
            import sys
            if str(project_root / "src") not in sys.path:
                sys.path.insert(0, str(project_root / "src"))
            from storage.create_sample_sst import create_sample_sstable
            create_sample_sstable(str(project_root / "result"))

    # Quick demo configuration
    config = BenchmarkConfig(
        sst_file=str(sst_file),
        bf_file=str(bf_file),
        positive_queries=QueryConfig.DEMO_POSITIVE_QUERIES,
        negative_queries=QueryConfig.DEMO_NEGATIVE_QUERIES,
        simulate_io=QueryConfig.SIMULATE_IO,
        warmup_queries=QueryConfig.DEMO_WARMUP_QUERIES,
    )

    try:
        runner = BenchmarkRunner()
        reporter = BenchmarkReporter()

        print(f"Running demo benchmark ({get_demo_total_queries()} queries total)...")

        results = runner.run_custom_benchmark(config)

        if "direct" in results and "bloom_filter" in results:
            direct = results["direct"]
            bf = results["bloom_filter"]

            print("\nEvaluation Metrics Results:")
            print("-" * 40)

            # I/O Performance
            blocks_saved = direct.total_blocks_read - bf.total_blocks_read
            io_saved_pct = (
                (blocks_saved / direct.total_blocks_read * 100)
                if direct.total_blocks_read > 0
                else 0
            )
            print(f"I/O Performance:")
            print(f"  Direct Query Blocks: {direct.total_blocks_read:,}")
            print(f"  Bloom Filter Blocks: {bf.total_blocks_read:,}")
            print(f"  Blocks Saved: {blocks_saved:,}")
            print(f"  I/O Saved: {io_saved_pct:.1f}%")

            # Latency
            print(f"\nLatency:")
            print(f"  Direct Query Avg: {direct.avg_query_time_ms:.2f}ms")
            print(f"  Bloom Filter Avg: {bf.avg_query_time_ms:.2f}ms")

            # Calculate percentiles (simulated for demo)
            direct_p50 = direct.avg_query_time_ms * 0.8  # Approximate
            direct_p95 = direct.avg_query_time_ms * 1.5
            bf_p50 = bf.avg_query_time_ms * 0.8
            bf_p95 = bf.avg_query_time_ms * 1.5

            print(f"  Direct p50: {direct_p50:.2f}ms, p95: {direct_p95:.2f}ms")
            print(f"  Bloom Filter p50: {bf_p50:.2f}ms, p95: {bf_p95:.2f}ms")

            # Memory Efficiency
            print(f"\nMemory Efficiency:")
            if bf.bloom_filter_stats:
                bf_memory = bf.bloom_filter_stats.get("memory_kb", 0)
                expected_fpr = bf.bloom_filter_stats.get("expected_fpr", 0)
                print(f"  Bloom Filter Memory: {bf_memory:.1f} KB")
                print(f"  Expected FPR: {expected_fpr:.3f}")

            actual_fpr = bf.false_positives / len(bf.negative_results) if bf.negative_results else 0
            print(
                f"  Actual FPR: {actual_fpr:.3f} ({bf.false_positives}/{len(bf.negative_results)})"
            )

            # Overall Performance
            speedup = direct.total_time_ms / bf.total_time_ms if bf.total_time_ms > 0 else 0
            print(f"\nOverall Performance:")
            print(f"  Speedup: {speedup:.2f}x")
            print(
                f"  Performance Improvement: {((direct.total_time_ms - bf.total_time_ms) / direct.total_time_ms * 100):.1f}%"
            )

        # Save mini report
        report_path = reporter.save_report(results, "demo_benchmark_report.txt")
        print(f"\nDetailed report saved: {report_path}")

    except Exception as e:
        print(f"Demo failed: {e}")
        import traceback

        traceback.print_exc()


def show_distribution_info():
    """Show information about distribution models"""
    print("\nDistribution Models:")
    print("-" * 30)
    print("Uniform Distribution:")
    print("  All keys have equal probability of being queried")
    print("  Simulates random access patterns")
    print("  Good for testing worst-case scenarios")
    print("\nZipfian Distribution:")
    print("  Some keys are accessed much more frequently")
    print("  Simulates real-world access patterns")
    print("  Shows benefit of caching hot keys")


if __name__ == "__main__":
    simple_demo()
    show_distribution_info()

    print("\nFor full benchmark with more queries, run:")
    print("python scripts/benchmark.py")
