"""
Centralized Configuration for Bloom Filter KVS Project

All configurable parameters are defined here for easy modification.
Modify these values to change behavior across demo, benchmark, and SSTable generation.
"""


# ==================== SSTable Configuration ====================
class SSTConfig:
    """SSTable generation configuration"""

    # Number of entries in sample SSTable
    ENTRY_COUNT = 1000  # Back to 1k for comparison

    # Number of domains to use for URL generation
    DOMAIN_COUNT = 1000  # More diverse domains

    # Maximum domains to download from Tranco (limit memory/bandwidth)
    MAX_TRANCO_DOMAINS = 10000  # Only download 10k instead of 1M

    # Base timestamp for entries (milliseconds since epoch)
    BASE_TIMESTAMP = 1640995200000  # 2022-01-01 00:00:00

    # Time interval between entries (milliseconds)
    TIMESTAMP_INTERVAL = 60000  # 1 minute


# ==================== Bloom Filter Configuration ====================
class BloomConfig:
    """Bloom Filter configuration"""

    # Expected false positive rate (0.01 = 1%)
    FALSE_POSITIVE_RATE = 0.01

    # Expected number of items (auto-calculated from SSTable size if not set)
    EXPECTED_ITEMS = None  # None = use SSTConfig.ENTRY_COUNT


# ==================== Query/Benchmark Configuration ====================
class QueryConfig:
    """Query and benchmark configuration"""

    # Demo configuration (small scale for quick testing)
    DEMO_POSITIVE_QUERIES = 300  # 30% positive
    DEMO_NEGATIVE_QUERIES = 700  # 70% negative
    DEMO_WARMUP_QUERIES = 10

    # Full benchmark configuration (Test with old settings)
    BENCHMARK_POSITIVE_QUERIES = 300  # 30% like old code
    BENCHMARK_NEGATIVE_QUERIES = 700  # 70% like old code
    BENCHMARK_WARMUP_QUERIES = 50

    # I/O Simulation - Realistic HDD latency for impressive speedup
    SIMULATE_IO = True

    # I/O timing parameters - Realistic HDD/Remote storage latencies
    # These values make I/O the dominant factor (not Python overhead)
    INDEX_SEARCH_TIME_MS = 1.0  # Index lookup
    BLOCK_READ_TIME_MS = 15.0  # HDD block read (realistic: 10-20ms)
    BLOOM_CHECK_TIME_MS = 0.01  # In-memory BF check (very fast)
    SST_LOOKUP_TIME_MS = 15.0  # Total SSTable lookup


# ==================== Dataset Configuration ====================
class DatasetConfig:
    """Dataset generation configuration"""

    # Whether to attempt downloading remote datasets
    USE_REMOTE_DATA = True

    # Cache duration for downloaded data (seconds)
    CACHE_DURATION = 24 * 3600  # 24 hours

    # Fallback domain lists
    FALLBACK_DOMAINS = ["google.com", "facebook.com", "amazon.com", "microsoft.com", "apple.com"]


# ==================== Output Configuration ====================
class OutputConfig:
    """Output file paths and settings"""

    # Default output directory
    OUTPUT_DIR = "result"

    # Report directory
    REPORT_DIR = "result/reports"

    # Default SSTable filename
    SST_FILENAME = "sample.sst"

    # Default Bloom Filter filename
    BF_FILENAME = "sample.sst.bf"


# ==================== Helper Functions ====================
def get_bloom_items():
    """Get expected items for Bloom Filter"""
    return BloomConfig.EXPECTED_ITEMS or SSTConfig.ENTRY_COUNT


def get_demo_total_queries():
    """Get total number of demo queries"""
    return QueryConfig.DEMO_POSITIVE_QUERIES + QueryConfig.DEMO_NEGATIVE_QUERIES


def get_benchmark_total_queries():
    """Get total number of benchmark queries"""
    return QueryConfig.BENCHMARK_POSITIVE_QUERIES + QueryConfig.BENCHMARK_NEGATIVE_QUERIES


def print_config_summary():
    """Print configuration summary"""
    print("=" * 60)
    print("CONFIGURATION SUMMARY")
    print("=" * 60)
    print(f"SSTable Entries: {SSTConfig.ENTRY_COUNT:,}")
    print(f"Bloom Filter FPR: {BloomConfig.FALSE_POSITIVE_RATE:.2%}")
    print(
        f"Demo Queries: {get_demo_total_queries():,} ({QueryConfig.DEMO_POSITIVE_QUERIES} pos / {QueryConfig.DEMO_NEGATIVE_QUERIES} neg)"
    )
    print(
        f"Benchmark Queries: {get_benchmark_total_queries():,} ({QueryConfig.BENCHMARK_POSITIVE_QUERIES} pos / {QueryConfig.BENCHMARK_NEGATIVE_QUERIES} neg)"
    )
    print(f"I/O Simulation: {'Enabled' if QueryConfig.SIMULATE_IO else 'Disabled'}")
    print("=" * 60)
