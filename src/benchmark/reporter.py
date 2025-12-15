"""Benchmark Reporter for generating performance reports"""

import os
import json
import statistics
from datetime import datetime
from typing import Dict, List
from .suite import BenchmarkResults


class BenchmarkReporter:
    """Generates reports from benchmark results"""

    def __init__(self):
        self.reports_dir = "result/reports"
        os.makedirs(self.reports_dir, exist_ok=True)

    def _calculate_percentiles(self, values: List[float]) -> Dict[str, float]:
        """Calculate latency percentiles (p50, p95, p99)"""
        if not values:
            return {"p50": 0, "p95": 0, "p99": 0}

        sorted_values = sorted(values)
        n = len(sorted_values)

        return {
            "p50": sorted_values[int(n * 0.50)] if n > 0 else 0,
            "p95": sorted_values[int(n * 0.95)] if n > 1 else sorted_values[0],
            "p99": sorted_values[int(n * 0.99)] if n > 1 else sorted_values[0],
        }

    def _get_query_breakdown(self, results: BenchmarkResults) -> Dict[str, int]:
        """Calculate query breakdown (TP/TN/FP/FN)"""
        # True Positives: positive queries that found the key
        tp = sum(1 for r in results.positive_results if r.found)
        # False Negatives: positive queries that didn't find the key
        fn = sum(1 for r in results.positive_results if not r.found)

        # False Positives: already tracked in results.false_positives
        fp = results.false_positives

        # True Negatives: negative queries correctly identified as not present
        # For Bloom Filter: queries where BF correctly said "not present"
        # Total negatives - False Positives = True Negatives
        total_negatives = len(results.negative_results)
        tn = total_negatives - fp

        return {
            "true_positives": tp,
            "false_negatives": fn,
            "true_negatives": tn,
            "false_positives": fp,
        }

    def generate_comparison_report(self, results: Dict[str, BenchmarkResults]) -> str:
        """Generate detailed comparison report"""

        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("QUERY ENGINE PERFORMANCE COMPARISON REPORT")
        report_lines.append("=" * 80)
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")

        if "direct" in results and "bloom_filter" in results:
            direct = results["direct"]
            bf = results["bloom_filter"]

            # Summary statistics
            report_lines.append("Summary Statistics:")
            report_lines.append("-" * 40)
            report_lines.append(f"Direct Query Total Time: {direct.total_time_ms:.2f} ms")
            report_lines.append(f"Bloom Filter Total Time: {bf.total_time_ms:.2f} ms")

            if direct.total_time_ms > 0:
                speedup = direct.total_time_ms / bf.total_time_ms
                report_lines.append(f"Overall Speedup: {speedup:.2f}x")
                improvement = (
                    (direct.total_time_ms - bf.total_time_ms) / direct.total_time_ms
                ) * 100
                report_lines.append(f"Performance Improvement: {improvement:.1f}%")

            report_lines.append("")

            # Query type breakdown
            report_lines.append("Query Type Breakdown:")
            report_lines.append("-" * 40)

            # Positive queries
            direct_pos_time = sum(r.query_time_ms for r in direct.positive_results)
            bf_pos_time = sum(r.query_time_ms for r in bf.positive_results)
            report_lines.append("Positive Queries:")
            report_lines.append(f"  Direct: {direct_pos_time:.2f} ms")
            report_lines.append(f"  Bloom Filter: {bf_pos_time:.2f} ms")
            if direct_pos_time > 0:
                pos_speedup = direct_pos_time / bf_pos_time
                report_lines.append(f"  Speedup: {pos_speedup:.2f}x")

            # Negative queries
            direct_neg_time = sum(r.query_time_ms for r in direct.negative_results)
            bf_neg_time = sum(r.query_time_ms for r in bf.negative_results)
            report_lines.append("Negative Queries:")
            report_lines.append(f"  Direct: {direct_neg_time:.2f} ms")
            report_lines.append(f"  Bloom Filter: {bf_neg_time:.2f} ms")
            if direct_neg_time > 0:
                neg_speedup = direct_neg_time / bf_neg_time
                report_lines.append(f"  Speedup: {neg_speedup:.2f}x")

            report_lines.append("")

            # Latency Percentiles
            report_lines.append("Latency Percentiles:")
            report_lines.append("-" * 40)

            # Calculate percentiles for both engines
            direct_times = [
                r.query_time_ms for r in direct.positive_results + direct.negative_results
            ]
            bf_times = [r.query_time_ms for r in bf.positive_results + bf.negative_results]

            direct_percentiles = self._calculate_percentiles(direct_times)
            bf_percentiles = self._calculate_percentiles(bf_times)

            report_lines.append("Direct Query:")
            report_lines.append(f"  p50 (median): {direct_percentiles['p50']:.4f} ms")
            report_lines.append(f"  p95: {direct_percentiles['p95']:.4f} ms")
            report_lines.append(f"  p99: {direct_percentiles['p99']:.4f} ms")

            report_lines.append("Bloom Filter Query:")
            report_lines.append(f"  p50 (median): {bf_percentiles['p50']:.4f} ms")
            report_lines.append(f"  p95: {bf_percentiles['p95']:.4f} ms")
            report_lines.append(f"  p99: {bf_percentiles['p99']:.4f} ms")

            report_lines.append("")

            # Query Breakdown (TP/TN/FP/FN)
            report_lines.append("Query Breakdown (Correctness):")
            report_lines.append("-" * 40)

            direct_breakdown = self._get_query_breakdown(direct)
            bf_breakdown = self._get_query_breakdown(bf)

            report_lines.append("Direct Query:")
            report_lines.append(f"  True Positives (TP): {direct_breakdown['true_positives']}")
            report_lines.append(f"  True Negatives (TN): {direct_breakdown['true_negatives']}")
            report_lines.append(f"  False Positives (FP): {direct_breakdown['false_positives']}")
            report_lines.append(f"  False Negatives (FN): {direct_breakdown['false_negatives']}")

            report_lines.append("Bloom Filter Query:")
            report_lines.append(f"  True Positives (TP): {bf_breakdown['true_positives']}")
            report_lines.append(f"  True Negatives (TN): {bf_breakdown['true_negatives']}")
            report_lines.append(f"  False Positives (FP): {bf_breakdown['false_positives']}")
            report_lines.append(f"  False Negatives (FN): {bf_breakdown['false_negatives']}")

            # Calculate accuracy and precision
            total_queries = len(direct.positive_results) + len(direct.negative_results)
            if total_queries > 0:
                direct_accuracy = (
                    (direct_breakdown["true_positives"] + direct_breakdown["true_negatives"])
                    / total_queries
                    * 100
                )
                bf_accuracy = (
                    (bf_breakdown["true_positives"] + bf_breakdown["true_negatives"])
                    / total_queries
                    * 100
                )
                report_lines.append(f"\nAccuracy:")
                report_lines.append(f"  Direct: {direct_accuracy:.2f}%")
                report_lines.append(f"  Bloom Filter: {bf_accuracy:.2f}%")

            report_lines.append("")

            # Throughput (QPS)
            report_lines.append("Throughput:")
            report_lines.append("-" * 40)

            # Convert ms to seconds for QPS calculation
            if direct.total_time_ms > 0:
                direct_qps = (total_queries / direct.total_time_ms) * 1000
                report_lines.append(f"Direct Query: {direct_qps:,.0f} queries/second")

            if bf.total_time_ms > 0:
                bf_qps = (total_queries / bf.total_time_ms) * 1000
                report_lines.append(f"Bloom Filter: {bf_qps:,.0f} queries/second")

                if direct.total_time_ms > 0:
                    qps_improvement = ((bf_qps - direct_qps) / direct_qps) * 100
                    report_lines.append(f"Throughput Improvement: {qps_improvement:.0f}%")

            report_lines.append("")

            # I/O Statistics
            report_lines.append("I/O Statistics:")
            report_lines.append("-" * 40)
            report_lines.append(f"Direct Query Blocks Read: {direct.total_blocks_read:,}")
            report_lines.append(f"Bloom Filter Blocks Read: {bf.total_blocks_read:,}")
            if direct.total_blocks_read > 0:
                io_reduction = (
                    (direct.total_blocks_read - bf.total_blocks_read) / direct.total_blocks_read
                ) * 100
                report_lines.append(f"I/O Reduction: {io_reduction:.1f}%")

            # False positive analysis
            if bf.false_positives > 0:
                total_negatives = len(bf.negative_results)
                fpr = (bf.false_positives / total_negatives) * 100
                report_lines.append(
                    f"False Positive Rate: {fpr:.2f}% ({bf.false_positives}/{total_negatives})"
                )

            report_lines.append("")

            # Memory overhead
            if bf.bloom_filter_stats:
                bf_stats = bf.bloom_filter_stats
                report_lines.append("Memory Overhead:")
                report_lines.append("-" * 40)
                report_lines.append(f"Bloom Filter Size: {bf_stats.get('memory_kb', 0):.1f} KB")
                report_lines.append(f"Hash Functions: {bf_stats.get('hash_functions', 0)}")
                report_lines.append(f"Expected FPR: {bf_stats.get('expected_fpr', 0):.3f}")
                report_lines.append("")

            # Configuration
            report_lines.append("Test Configuration:")
            report_lines.append("-" * 40)
            report_lines.append(f"Positive Queries: {len(direct.positive_results):,}")
            report_lines.append(f"Negative Queries: {len(direct.negative_results):,}")
            report_lines.append(f"I/O Simulation: {direct.config.simulate_io}")
            report_lines.append(f"Warmup Queries: {direct.config.warmup_queries}")

        return "\n".join(report_lines)

    def save_report(self, results: Dict[str, BenchmarkResults], filename: str = None) -> str:
        """Save comparison report to file"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"benchmark_report_{timestamp}.txt"

        report_content = self.generate_comparison_report(results)
        report_path = os.path.join(self.reports_dir, filename)

        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_content)

        return report_path

    def save_json_results(self, results: Dict[str, BenchmarkResults], filename: str = None) -> str:
        """Save raw results as JSON for further analysis"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"benchmark_results_{timestamp}.json"

        # Convert results to JSON-serializable format
        json_data = {}
        for engine_name, result in results.items():
            # Calculate additional metrics
            query_times = [
                r.query_time_ms for r in result.positive_results + result.negative_results
            ]
            percentiles = self._calculate_percentiles(query_times)
            breakdown = self._get_query_breakdown(result)

            total_queries = len(result.positive_results) + len(result.negative_results)
            qps = (total_queries / result.total_time_ms * 1000) if result.total_time_ms > 0 else 0
            accuracy = (
                ((breakdown["true_positives"] + breakdown["true_negatives"]) / total_queries * 100)
                if total_queries > 0
                else 0
            )

            json_data[engine_name] = {
                "engine_name": result.engine_name,
                "total_time_ms": result.total_time_ms,
                "avg_query_time_ms": result.avg_query_time_ms,
                "total_blocks_read": result.total_blocks_read,
                "false_positives": result.false_positives,
                "positive_queries_count": result.config.positive_queries,
                "negative_queries_count": result.config.negative_queries,
                "bloom_filter_stats": result.bloom_filter_stats,
                # Enhanced metrics
                "percentiles": percentiles,
                "query_breakdown": breakdown,
                "throughput_qps": qps,
                "accuracy_pct": accuracy,
            }

        json_path = os.path.join(self.reports_dir, filename)

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(json_data, f, indent=2)

        return json_path

    def generate_csv_summary(self, results_history: List[Dict]) -> str:
        """Generate CSV summary of multiple benchmark runs"""
        if not results_history:
            return ""

        csv_lines = []
        csv_lines.append(
            "timestamp,engine,total_time_ms,avg_query_time_ms,blocks_read,false_positives"
        )

        for run in results_history:
            timestamp = datetime.fromtimestamp(run["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
            for engine_name, result in run["results"].items():
                csv_lines.append(
                    f"{timestamp},{engine_name},{result.total_time_ms:.2f},"
                    f"{result.avg_query_time_ms:.2f},{result.total_blocks_read},"
                    f"{result.false_positives}"
                )

        return "\n".join(csv_lines)
