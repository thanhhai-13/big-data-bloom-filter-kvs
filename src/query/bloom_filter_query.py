"""Bloom Filter Optimized Query Engine

This engine performs optimized SSTable lookups using:
1. Bloom Filter pre-check
2. SSTable lookup only if BF says "maybe"
3. Early termination for negative queries
"""

import time
from .base import QueryEngine, QueryResult
from storage.file_utils import SSTFileReader
from filter.bloom_filter import BloomFilter


class BloomFilterQueryEngine(QueryEngine):
    """Query engine optimized with Bloom Filter"""

    def __init__(self, sst_file: str, bf_file: str, simulate_io: bool = True):
        super().__init__("Bloom Filter Optimized Query")
        self.sst_file = sst_file
        self.bf_file = bf_file
        self.simulate_io = simulate_io
        self.reader = None
        self.bloom_filter = None

        # Performance parameters
        self.bf_check_time_ms = 0.001  # Bloom filter check is very fast
        self.sst_lookup_time_ms = 1.0  # SSTable lookup time

    def setup(self) -> None:
        """Initialize SSTable reader and Bloom Filter"""
        self.reader = SSTFileReader(self.sst_file)
        self.reader.__enter__()
        self.bloom_filter = BloomFilter.load_from_file(self.bf_file)

    def cleanup(self) -> None:
        """Cleanup resources"""
        if self.reader:
            self.reader.__exit__(None, None, None)

    def lookup(self, key: str) -> QueryResult:
        """Perform Bloom Filter optimized lookup"""
        start_time = time.perf_counter()

        # Step 1: Check Bloom Filter first
        if self.simulate_io:
            time.sleep(self.bf_check_time_ms / 1000)

        bf_result = self.bloom_filter.contains(key)

        if not bf_result:
            # Bloom Filter says "definitely not present"
            # No need to check SSTable - early termination!
            query_time_ms = (time.perf_counter() - start_time) * 1000

            return QueryResult(
                key=key,
                found=False,
                value=None,
                query_time_ms=query_time_ms,
                blocks_read=0,
                bloom_filter_checked=True,
                false_positive=False,
            )

        # Step 2: Bloom Filter says "maybe present"
        # Need to check SSTable to confirm
        if self.simulate_io:
            time.sleep(self.sst_lookup_time_ms / 1000)

        found = False
        value = None
        false_positive = False

        try:
            entry = self.reader.find_entry(key)
            if entry:
                found = True
                value = entry.value
            else:
                # Bloom Filter said "maybe" but key not in SSTable
                # This is a false positive
                false_positive = True
        except Exception:
            false_positive = True

        query_time_ms = (time.perf_counter() - start_time) * 1000

        return QueryResult(
            key=key,
            found=found,
            value=value,
            query_time_ms=query_time_ms,
            blocks_read=1 if bf_result else 0,
            bloom_filter_checked=True,
            false_positive=false_positive,
        )

    def get_bloom_filter_stats(self) -> dict:
        """Get Bloom Filter statistics"""
        if not self.bloom_filter:
            return {}

        return {
            "bit_array_size": self.bloom_filter.m,
            "hash_functions": self.bloom_filter.k,
            "expected_fpr": self.bloom_filter.fpr,
            "items_added": self.bloom_filter.items_added,
            "memory_kb": self.bloom_filter.m / 8 / 1024,
        }
