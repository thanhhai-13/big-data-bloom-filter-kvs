"""Query Engine Package

This package provides different query strategies for LSM-tree key-value stores:
- DirectQuery: Direct SSTable lookup without Bloom Filter
- BloomFilterQuery: Optimized lookup with Bloom Filter
"""

from .base import QueryEngine, QueryResult
from .direct_query import DirectQueryEngine
from .bloom_filter_query import BloomFilterQueryEngine

__all__ = ["QueryEngine", "QueryResult", "DirectQueryEngine", "BloomFilterQueryEngine"]
