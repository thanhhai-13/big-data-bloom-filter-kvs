"""Base classes for query engines"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, List


@dataclass
class QueryResult:
    """Result of a query operation"""

    key: str
    found: bool
    value: Optional[str] = None
    query_time_ms: float = 0.0
    blocks_read: int = 0
    bloom_filter_checked: bool = False
    false_positive: bool = False


class QueryEngine(ABC):
    """Abstract base class for query engines"""

    def __init__(self, name: str):
        self.name = name
        self.stats = {
            "total_queries": 0,
            "total_time_ms": 0.0,
            "blocks_read": 0,
            "cache_hits": 0,
        }

    @abstractmethod
    def lookup(self, key: str) -> QueryResult:
        """Perform a key lookup"""
        pass

    @abstractmethod
    def setup(self) -> None:
        """Setup the query engine"""
        pass

    @abstractmethod
    def cleanup(self) -> None:
        """Cleanup resources"""
        pass

    def batch_lookup(self, keys: List[str]) -> List[QueryResult]:
        """Perform batch lookup"""
        results = []
        for key in keys:
            result = self.lookup(key)
            results.append(result)
            self._update_stats(result)
        return results

    def _update_stats(self, result: QueryResult) -> None:
        """Update internal statistics"""
        self.stats["total_queries"] += 1
        self.stats["total_time_ms"] += result.query_time_ms
        self.stats["blocks_read"] += result.blocks_read

    def get_stats(self) -> dict:
        """Get query statistics"""
        stats = self.stats.copy()
        if stats["total_queries"] > 0:
            stats["avg_time_ms"] = stats["total_time_ms"] / stats["total_queries"]
            stats["avg_blocks_per_query"] = stats["blocks_read"] / stats["total_queries"]
        return stats

    def reset_stats(self) -> None:
        """Reset statistics"""
        self.stats = {
            "total_queries": 0,
            "total_time_ms": 0.0,
            "blocks_read": 0,
            "cache_hits": 0,
        }

    def __enter__(self):
        self.setup()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
