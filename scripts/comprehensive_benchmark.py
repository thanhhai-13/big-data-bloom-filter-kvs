#!/usr/bin/env python3
"""
Comprehensive Benchmark Suite - Multiple Experiment Configurations
Runs various benchmark scenarios to provide comprehensive performance analysis
"""
import sys
import os
import json
from pathlib import Path
from datetime import datetime

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from benchmark import BenchmarkRunner, BenchmarkReporter
from benchmark.suite import BenchmarkConfig


class ComprehensiveBenchmark:
    """Run multiple benchmark experiments with different configurations"""

    def __init__(self, sst_file: str, bf_file: str):
        self.sst_file = sst_file
        self.bf_file = bf_file
        self.runner = BenchmarkRunner()
        self.reporter = BenchmarkReporter()
        self.all_results = []

    def run_experiment(self, name: str, config: BenchmarkConfig):
        """Run a single experiment"""
        print(f"\n{'='*70}")
        print(f"EXPERIMENT: {name}")
        print(f"{'='*70}")
        print(f"Configuration:")
        print(f"  - Positive queries: {config.positive_queries}")
        print(f"  - Negative queries: {config.negative_queries}")
        print(f"  - Total queries: {config.positive_queries + config.negative_queries}")
        print(f"  - Simulate I/O: {config.simulate_io}")
        print(f"  - Warmup queries: {config.warmup_queries}")
        print()

        # Run benchmark
        results = self.runner.run_custom_benchmark(config)

        # Calculate metrics
        if "direct" in results and "bloom_filter" in results:
            direct = results["direct"]
            bf = results["bloom_filter"]

            speedup = direct.total_time_ms / bf.total_time_ms if bf.total_time_ms > 0 else 0
            io_reduction = (
                ((direct.total_blocks_read - bf.total_blocks_read) / direct.total_blocks_read * 100)
                if direct.total_blocks_read > 0
                else 0
            )

            total_queries = config.positive_queries + config.negative_queries
            direct_qps = (
                (total_queries / direct.total_time_ms * 1000) if direct.total_time_ms > 0 else 0
            )
            bf_qps = (total_queries / bf.total_time_ms * 1000) if bf.total_time_ms > 0 else 0

            # Get query breakdown
            bf_breakdown = self.reporter._get_query_breakdown(bf)
            accuracy = (
                (bf_breakdown["true_positives"] + bf_breakdown["true_negatives"])
                / total_queries
                * 100
            )
            fpr = (
                (bf_breakdown["false_positives"] / config.negative_queries * 100)
                if config.negative_queries > 0
                else 0
            )

            print(f"Results:")
            print(
                f"  Direct Query:    {direct.total_time_ms:8.2f} ms, {direct.total_blocks_read:5d} blocks, {direct_qps:6,.0f} QPS"
            )
            print(
                f"  Bloom Filter:    {bf.total_time_ms:8.2f} ms, {bf.total_blocks_read:5d} blocks, {bf_qps:6,.0f} QPS"
            )
            print(f"  Speedup:         {speedup:.2f}x")
            print(f"  I/O Reduction:   {io_reduction:.1f}%")
            print(f"  Accuracy:        {accuracy:.2f}%")
            print(
                f"  False Positive Rate: {fpr:.2f}% ({bf_breakdown['false_positives']}/{config.negative_queries})"
            )

            # Store results
            self.all_results.append(
                {
                    "experiment_name": name,
                    "timestamp": datetime.now().isoformat(),
                    "config": {
                        "positive_queries": config.positive_queries,
                        "negative_queries": config.negative_queries,
                        "total_queries": total_queries,
                        "simulate_io": config.simulate_io,
                        "warmup_queries": config.warmup_queries,
                    },
                    "metrics": {
                        "direct_time_ms": direct.total_time_ms,
                        "bf_time_ms": bf.total_time_ms,
                        "direct_blocks": direct.total_blocks_read,
                        "bf_blocks": bf.total_blocks_read,
                        "speedup": speedup,
                        "io_reduction_pct": io_reduction,
                        "direct_qps": direct_qps,
                        "bf_qps": bf_qps,
                        "accuracy_pct": accuracy,
                        "false_positive_rate_pct": fpr,
                        "false_positives": bf_breakdown["false_positives"],
                        "query_breakdown": bf_breakdown,
                    },
                }
            )

            return results

    def run_all_experiments(self):
        """Run comprehensive set of experiments"""

        print(f"\n{'#'*70}")
        print(f"# COMPREHENSIVE BENCHMARK SUITE")
        print(f"# Running multiple experiments with different configurations")
        print(f"# Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'#'*70}")

        # Experiment 1: Baseline (30/70 distribution)
        self.run_experiment(
            "Baseline: 300 Positive / 700 Negative",
            BenchmarkConfig(
                sst_file=self.sst_file,
                bf_file=self.bf_file,
                positive_queries=300,
                negative_queries=700,
                simulate_io=True,
                warmup_queries=50,
            ),
        )

        # Experiment 2: Balanced distribution (50/50)
        self.run_experiment(
            "Balanced: 500 Positive / 500 Negative",
            BenchmarkConfig(
                sst_file=self.sst_file,
                bf_file=self.bf_file,
                positive_queries=500,
                negative_queries=500,
                simulate_io=True,
                warmup_queries=50,
            ),
        )

        # Experiment 3: High negative ratio (10/90)
        self.run_experiment(
            "High Negative: 100 Positive / 900 Negative",
            BenchmarkConfig(
                sst_file=self.sst_file,
                bf_file=self.bf_file,
                positive_queries=100,
                negative_queries=900,
                simulate_io=True,
                warmup_queries=50,
            ),
        )

        # Experiment 4: High positive ratio (70/30)
        self.run_experiment(
            "High Positive: 700 Positive / 300 Negative",
            BenchmarkConfig(
                sst_file=self.sst_file,
                bf_file=self.bf_file,
                positive_queries=700,
                negative_queries=300,
                simulate_io=True,
                warmup_queries=50,
            ),
        )

        # Experiment 5: Large scale (2000 queries)
        self.run_experiment(
            "Large Scale: 600 Positive / 1400 Negative (2000 total)",
            BenchmarkConfig(
                sst_file=self.sst_file,
                bf_file=self.bf_file,
                positive_queries=600,
                negative_queries=1400,
                simulate_io=True,
                warmup_queries=100,
            ),
        )

        # Experiment 6: Baseline without I/O simulation
        self.run_experiment(
            "No I/O Simulation: 300 Positive / 700 Negative",
            BenchmarkConfig(
                sst_file=self.sst_file,
                bf_file=self.bf_file,
                positive_queries=300,
                negative_queries=700,
                simulate_io=False,  # No I/O delay
                warmup_queries=50,
            ),
        )

        # Experiment 7: Very low positive ratio (5/95) - Bloom Filter best case
        self.run_experiment(
            "Very Low Positive: 50 Positive / 950 Negative (Best Case)",
            BenchmarkConfig(
                sst_file=self.sst_file,
                bf_file=self.bf_file,
                positive_queries=50,
                negative_queries=950,
                simulate_io=True,
                warmup_queries=50,
            ),
        )

        # Save comprehensive results
        self.save_comprehensive_report()

    def save_comprehensive_report(self):
        """Save comprehensive JSON report with all experiments"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"comprehensive_benchmark_{timestamp}.json"
        filepath = os.path.join(self.reporter.reports_dir, filename)

        report = {
            "benchmark_suite": "Comprehensive Multi-Experiment Benchmark",
            "timestamp": datetime.now().isoformat(),
            "sst_file": self.sst_file,
            "bf_file": self.bf_file,
            "total_experiments": len(self.all_results),
            "experiments": self.all_results,
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

        print(f"\n{'='*70}")
        print(f"COMPREHENSIVE REPORT SAVED")
        print(f"{'='*70}")
        print(f"File: {filepath}")
        print(f"Total Experiments: {len(self.all_results)}")

        # Print summary table (aligned, fixed-width)
        print(f"\n{'='*100}")
        print("SUMMARY TABLE")
        print(f"{'='*100}")
        print(
            f"{'Experiment':<65}"
            f"{'Speedup':>10}"
            f"{'IO Reduce':>14}"
            f"{'FPR':>9}"
        )
        print(f"{'-'*100}")

        for result in self.all_results:
            name = result["experiment_name"]
            m = result["metrics"]
            print(
                f"{name:<65}"
                f"{m['speedup']:>9.2f}x"
                f"{m['io_reduction_pct']:>12.1f}%"
                f"{m['false_positive_rate_pct']:>8.2f}%"
            )

        print(f"{'='*100}\n")

def main():
    # File paths
    project_root = Path(__file__).resolve().parent.parent
    sst_file = project_root / "result" / "sample.sst"
    bf_file = project_root / "result" / "sample.sst.bf"

    # Check files exist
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

    # Run comprehensive benchmark
    benchmark = ComprehensiveBenchmark(str(sst_file), str(bf_file))

    try:
        benchmark.run_all_experiments()
    except KeyboardInterrupt:
        print("\n\nBenchmark interrupted by user.")
        if benchmark.all_results:
            print("Saving partial results...")
            benchmark.save_comprehensive_report()
    except Exception as e:
        print(f"\n\nError during benchmark: {e}")
        import traceback

        traceback.print_exc()
        if benchmark.all_results:
            print("Saving partial results...")
            benchmark.save_comprehensive_report()


if __name__ == "__main__":
    main()
