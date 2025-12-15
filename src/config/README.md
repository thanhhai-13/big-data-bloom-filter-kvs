# Configuration Module

This directory contains centralized configuration for all tunable parameters in the Bloom Filter KVS project.

## Quick Start

All configuration is managed through `config.py`. To change parameters, simply edit the class attributes:

```python
# src/config/config.py

class SSTConfig:
    ENTRY_COUNT = 1000  # Change SSTable size here
    
class QueryConfig:
    DEMO_POSITIVE_QUERIES = 300   # Change demo query counts
    DEMO_NEGATIVE_QUERIES = 700
```

After changing config values, all scripts (`demo.py`, `benchmark.py`, etc.) will automatically use the new values.

## Configuration Classes

### SSTConfig
Controls SSTable generation parameters.

- `ENTRY_COUNT`: Number of entries in sample SSTable (default: 1000)
- `DOMAIN_COUNT`: Number of domains for URL generation (default: 100)
- `BASE_TIMESTAMP`: Starting timestamp for entries in milliseconds (default: 2022-01-01)
- `TIMESTAMP_INTERVAL`: Time between entries in milliseconds (default: 60000 = 1 minute)

### BloomConfig
Controls Bloom Filter parameters.

- `FALSE_POSITIVE_RATE`: Expected FPR (default: 0.01 = 1%)
- `EXPECTED_ITEMS`: Number of expected items, None = use SSTConfig.ENTRY_COUNT

### QueryConfig
Controls query and benchmark parameters.

**Demo Configuration** (quick testing):
- `DEMO_POSITIVE_QUERIES`: Positive queries for demo (default: 300)
- `DEMO_NEGATIVE_QUERIES`: Negative queries for demo (default: 700)
- `DEMO_WARMUP_QUERIES`: Warmup queries (default: 10)

**Benchmark Configuration** (full benchmark):
- `BENCHMARK_POSITIVE_QUERIES`: Positive queries (default: 3000)
- `BENCHMARK_NEGATIVE_QUERIES`: Negative queries (default: 7000)
- `BENCHMARK_WARMUP_QUERIES`: Warmup queries (default: 50)

**I/O Simulation**:
- `SIMULATE_IO`: Enable simulated I/O delays (default: True)
- `INDEX_SEARCH_TIME_MS`: Index search latency (default: 0.5ms)
- `BLOCK_READ_TIME_MS`: Block read latency (default: 1.0ms)
- `BLOOM_CHECK_TIME_MS`: Bloom Filter check latency (default: 0.01ms)
- `SST_LOOKUP_TIME_MS`: SSTable lookup latency (default: 1.0ms)

### DatasetConfig
Controls dataset generation.

- `USE_REMOTE_DATA`: Download remote datasets (default: True)
- `CACHE_DURATION`: Cache duration in seconds (default: 24 hours)
- `FALLBACK_DOMAINS`: Fallback domain list

### OutputConfig
Controls output paths.

- `OUTPUT_DIR`: Output directory (default: "result")
- `REPORT_DIR`: Report directory (default: "result/reports")
- `SST_FILENAME`: SSTable filename (default: "sample.sst")
- `BF_FILENAME`: Bloom filter filename (default: "sample.sst.bf")

## Helper Functions

- `get_bloom_items()`: Returns expected items for Bloom Filter
- `get_demo_total_queries()`: Returns total demo queries
- `get_benchmark_total_queries()`: Returns total benchmark queries
- `print_config_summary()`: Prints current configuration summary

## Example Usage

### View Current Configuration

```python
from src.config.config import print_config_summary
print_config_summary()
```

### Change Configuration Programmatically

```python
from src.config import config

# Increase SSTable size
config.SSTConfig.ENTRY_COUNT = 5000

# Change FPR to 0.5%
config.BloomConfig.FALSE_POSITIVE_RATE = 0.005

# Increase benchmark queries
config.QueryConfig.BENCHMARK_POSITIVE_QUERIES = 5000
config.QueryConfig.BENCHMARK_NEGATIVE_QUERIES = 15000
```

### Run with Custom Config

```bash
# Edit src/config/config.py first, then:
python demo.py
python benchmark.py
```

## Configuration Impact

| Parameter | Affects | Impact |
|-----------|---------|--------|
| `ENTRY_COUNT` | SSTable size, Bloom Filter size | Larger = more comprehensive test |
| `FALSE_POSITIVE_RATE` | Bloom Filter accuracy | Lower = more memory, fewer false positives |
| `DEMO_*_QUERIES` | Demo runtime | More queries = longer but more accurate |
| `BENCHMARK_*_QUERIES` | Benchmark runtime | More queries = more statistically significant |
| `SIMULATE_IO` | Benchmark realism | True = consistent, False = actual I/O timing |
