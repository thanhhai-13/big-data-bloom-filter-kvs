"""Benchmark Suite for Query Engine Performance Testing"""

import time
from typing import List, Dict, Any
from dataclasses import dataclass
from query import DirectQueryEngine, BloomFilterQueryEngine
from dataset.dataset_generator import DatasetGenerator


@dataclass
class BenchmarkConfig:
    """Configuration for benchmark runs"""

    sst_file: str
    bf_file: str
    positive_queries: int = 300
    negative_queries: int = 700
    simulate_io: bool = True
    warmup_queries: int = 50


@dataclass
class BenchmarkResults:
    """Results from a benchmark run"""

    engine_name: str
    config: BenchmarkConfig
    positive_results: List[Any]
    negative_results: List[Any]
    total_time_ms: float
    avg_query_time_ms: float
    total_blocks_read: int
    false_positives: int = 0
    bloom_filter_stats: Dict[str, Any] = None


class BenchmarkSuite:
    """Comprehensive benchmark suite for query engines"""

    def __init__(self, config: BenchmarkConfig):
        self.config = config
        self.results = {}

    def run_all_benchmarks(self) -> Dict[str, BenchmarkResults]:
        """Run all benchmark scenarios"""

        # Setup test data
        positive_queries, negative_queries = self._prepare_test_data()

        # Benchmark 1: Direct SSTable Query (No Bloom Filter)
        direct_results = self._benchmark_direct_query(positive_queries, negative_queries)
        self.results["direct"] = direct_results

        # Benchmark 2: Bloom Filter Optimized Query
        bf_results = self._benchmark_bloom_filter_query(positive_queries, negative_queries)
        self.results["bloom_filter"] = bf_results

        return self.results

    def _prepare_test_data(self) -> tuple:
        """Prepare positive and negative test queries"""
        from storage.file_utils import SSTFileReader

        print("Preparing test queries...")

        # Read existing keys from SSTable as positive queries
        try:
            print(
                f"Reading {self.config.positive_queries} keys from SSTable for positive queries..."
            )
            with SSTFileReader(self.config.sst_file) as reader:
                all_entries = reader.read_all_entries()
                # Use actual SSTable keys as positive queries
                all_keys = [entry.key for entry in all_entries]

                # Sample from SSTable keys
                import random

                if len(all_keys) >= self.config.positive_queries:
                    positive_queries = random.sample(all_keys, self.config.positive_queries)
                else:
                    positive_queries = all_keys
                    print(
                        f"Warning: SSTable has only {len(all_keys)} keys, using all for positive queries"
                    )
        except Exception as e:
            print(f"Error reading SSTable keys: {e}")
            print("Falling back to generated URLs...")
            generator = DatasetGenerator()
            generator.process_datasets(pos_count=self.config.positive_queries, neg_count=0)
            positive_queries = generator.positive_urls[: self.config.positive_queries]

        # Generate negative queries (phishing URLs)
        print(f"Generating {self.config.negative_queries} phishing URLs for negative queries...")
        generator = DatasetGenerator()

        # Only get phishing URLs - load just what we need
        import os

        phising_path = os.path.join(generator.data_dir, "phising.csv")

        # Load only the number we need (plus small buffer for safety)
        needed_count = self.config.negative_queries + 100  # Small buffer
        phishing_urls = generator.load_csv_data(phising_path, 1, max_rows=needed_count)

        if not phishing_urls or len(phishing_urls) < self.config.negative_queries:
            # Try URLhaus if local file doesn't have enough
            print(f"Need more phishing URLs, downloading from URLhaus...")
            phishing_urls = generator.download_urlhaus()

        # Normalize and sample exactly what we need
        phishing_urls = [u.replace("http://", "https://") for u in phishing_urls]
        negative_queries = phishing_urls[: self.config.negative_queries]

        print(
            f"Prepared {len(positive_queries)} positive and {len(negative_queries)} negative queries"
        )
        return positive_queries, negative_queries

    def _benchmark_direct_query(
        self, positive_queries: List[str], negative_queries: List[str]
    ) -> BenchmarkResults:
        """Benchmark direct SSTable query engine"""
        with DirectQueryEngine(self.config.sst_file, self.config.simulate_io) as engine:
            # Warmup
            if self.config.warmup_queries > 0:
                warmup_keys = positive_queries[: self.config.warmup_queries]
                for key in warmup_keys:
                    engine.lookup(key)
                engine.reset_stats()

            start_time = time.perf_counter()

            # Test positive queries
            positive_results = engine.batch_lookup(positive_queries)

            # Test negative queries
            negative_results = engine.batch_lookup(negative_queries)

            total_time_ms = (time.perf_counter() - start_time) * 1000
            stats = engine.get_stats()

            return BenchmarkResults(
                engine_name="Direct SSTable Query",
                config=self.config,
                positive_results=positive_results,
                negative_results=negative_results,
                total_time_ms=total_time_ms,
                avg_query_time_ms=stats.get("avg_time_ms", 0),
                total_blocks_read=stats.get("blocks_read", 0),
            )

    def _benchmark_bloom_filter_query(
        self, positive_queries: List[str], negative_queries: List[str]
    ) -> BenchmarkResults:
        """Benchmark Bloom Filter optimized query engine"""
        with BloomFilterQueryEngine(
            self.config.sst_file, self.config.bf_file, self.config.simulate_io
        ) as engine:
            # Warmup
            if self.config.warmup_queries > 0:
                warmup_keys = positive_queries[: self.config.warmup_queries]
                for key in warmup_keys:
                    engine.lookup(key)
                engine.reset_stats()

            start_time = time.perf_counter()

            # Test positive queries
            positive_results = engine.batch_lookup(positive_queries)

            # Test negative queries
            negative_results = engine.batch_lookup(negative_queries)

            total_time_ms = (time.perf_counter() - start_time) * 1000
            stats = engine.get_stats()

            # Count false positives
            false_positives = sum(1 for r in negative_results if r.false_positive)

            return BenchmarkResults(
                engine_name="Bloom Filter Optimized Query",
                config=self.config,
                positive_results=positive_results,
                negative_results=negative_results,
                total_time_ms=total_time_ms,
                avg_query_time_ms=stats.get("avg_time_ms", 0),
                total_blocks_read=stats.get("blocks_read", 0),
                false_positives=false_positives,
                bloom_filter_stats=engine.get_bloom_filter_stats(),
            )
