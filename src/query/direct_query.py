"""Direct SSTable Query Engine (No Bloom Filter)

This engine performs direct SSTable lookups using:
1. Binary search on index
2. Block reading for exact key lookup
3. No Bloom Filter optimization
"""

import time
from typing import List, Tuple, Optional
from .base import QueryEngine, QueryResult
from storage.file_utils import SSTFileReader


class DirectQueryEngine(QueryEngine):
    """Query engine that performs direct SSTable lookups without Bloom Filter"""

    def __init__(self, sst_file: str, simulate_io: bool = True):
        super().__init__("Direct SSTable Query")
        self.sst_file = sst_file
        self.simulate_io = simulate_io
        self.reader = None
        self.index_cache = None

        # I/O simulation parameters
        self.index_search_time_ms = 0.5  # Time for binary search on index
        self.block_read_time_ms = 1.0  # Time to read one block from disk

    def setup(self) -> None:
        """Initialize SSTable reader and build index cache"""
        self.reader = SSTFileReader(self.sst_file)
        self.reader.__enter__()
        self.index_cache = self._build_index_cache()

    def cleanup(self) -> None:
        """Cleanup resources"""
        if self.reader:
            self.reader.__exit__(None, None, None)

    def _build_index_cache(self) -> List[Tuple[str, int]]:
        """Build sorted index cache for binary search

        In a real LSM-tree, this would read the actual index structure.
        For simulation, we build it from all entries.
        """
        try:
            entries = self.reader.read_all_entries()

            # Build (key, block_id) index - assume 50 entries per block
            index = []
            for i, entry in enumerate(entries):
                block_id = i // 50
                index.append((entry.key, block_id))

            return sorted(index, key=lambda x: x[0])
        except Exception:
            return []

    def lookup(self, key: str) -> QueryResult:
        """Perform direct SSTable lookup"""
        start_time = time.perf_counter()

        # Step 1: Binary search on index
        if self.simulate_io:
            time.sleep(self.index_search_time_ms / 1000)

        block_id = self._binary_search_index(key)
        blocks_read = 0
        found = False
        value = None

        if block_id is not None:
            # Step 2: Read block and search for exact key
            found, value = self._read_block_for_key(block_id, key)
            blocks_read = 1
        else:
            # Key not found in index, but check adjacent blocks to be thorough
            # This simulates worst-case scenario where we still need I/O
            if self.simulate_io:
                time.sleep(self.block_read_time_ms / 1000)
            blocks_read = 1

        query_time_ms = (time.perf_counter() - start_time) * 1000

        return QueryResult(
            key=key,
            found=found,
            value=value,
            query_time_ms=query_time_ms,
            blocks_read=blocks_read,
            bloom_filter_checked=False,
        )

    def _binary_search_index(self, key: str) -> Optional[int]:
        """Binary search on index to find potential block"""
        if not self.index_cache:
            return None

        left, right = 0, len(self.index_cache) - 1
        best_block = None

        while left <= right:
            mid = (left + right) // 2
            mid_key, block_id = self.index_cache[mid]

            if mid_key == key:
                return block_id
            elif mid_key < key:
                best_block = block_id  # This block might contain the key
                left = mid + 1
            else:
                right = mid - 1

        # Return the best candidate block
        return best_block

    def _read_block_for_key(self, block_id: int, key: str) -> Tuple[bool, Optional[str]]:
        """Read block and search for exact key"""
        # Simulate block I/O time
        if self.simulate_io:
            time.sleep(self.block_read_time_ms / 1000)

        # In real implementation, this would:
        # 1. Seek to block offset in file
        # 2. Read block data
        # 3. Parse entries in block
        # 4. Search for exact key match

        # For simulation, use the SSTable reader
        try:
            entry = self.reader.find_entry(key)
            if entry:
                return True, entry.value
            return False, None
        except Exception:
            return False, None

    def get_index_stats(self) -> dict:
        """Get statistics about the index"""
        return {
            "index_entries": len(self.index_cache) if self.index_cache else 0,
            "estimated_blocks": len(self.index_cache) // 50 if self.index_cache else 0,
            "index_search_time_ms": self.index_search_time_ms,
            "block_read_time_ms": self.block_read_time_ms,
        }
