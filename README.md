# Bloom Filter Optimized Key-Value Store Database

## Project Overview

This project aims to **experiment and evaluate the effectiveness of Bloom Filter** optimization in **key-value storage databases** across multiple workload scenarios. The implementation uses SSTable (Sorted String Table) as the storage layer and compares performance between direct lookups and Bloom Filter-optimized lookups.

**Key Components:**
- **Bloom Filter**: Probabilistic data structure for fast membership testing with configurable false positive rate
- **SSTable Storage**: Block-based sorted key-value storage simulating disk-based systems
- **Benchmarking Suite**: Comprehensive performance evaluation framework with multiple scenarios

## Dataset

The project uses real-world URL datasets downloaded automatically at runtime:

### Tranco Top Domains (Positive Queries)
- **Source**: [Tranco List](https://tranco-list.eu/) - Top 1 million domains
- **Download**: Automatic from `https://tranco-list.eu/top-1m.csv.zip`
- **Usage**: Legitimate domains for generating positive queries (keys that exist in SSTable)
- **Size**: Configurable (default: 10,000 domains)
- **Fallback**: `data/legit.csv` (backup if download fails)

### URLhaus Malicious URLs (Negative Queries)
- **Source**: [URLhaus](https://urlhaus.abuse.ch/) - Malicious URL database
- **Download**: Automatic from `https://urlhaus.abuse.ch/downloads/csv/`
- **Usage**: Malicious URLs for negative queries (keys that don't exist in SSTable)
- **Cache**: Results cached in `data/urlhaus_cache.json` (24-hour validity)
- **Fallback**: `data/phising.csv` (backup if download fails)

**Note**: Files in `data/` folder are only used as fallback when live downloads fail. The benchmarks will automatically download fresh data on first run.

## Project Structure

```
big-data-bloom-filter-kvs/
├── data/                          # Dataset files
│   ├── legit.csv                  # Legitimate URLs (~300K entries)
│   ├── phising.csv                # Phishing URLs (~80K entries)
│   └── urlhaus_cache.json         # URLhaus database
│
├── scripts/                       # Benchmark scripts
│   ├── demo_benchmark.py          # Quick demo (1000 queries)
│   ├── benchmark.py               # Standard benchmark
│   └── comprehensive_benchmark.py # Full evaluation suite (7 scenarios)
│
├── src/                           # Source code
│   ├── benchmark/                 # Benchmarking framework
│   ├── config/                    # Configuration management
│   ├── dataset/                   # Dataset loading & query generation
│   ├── filter/                    # Bloom Filter implementation
│   ├── query/                     # Query engines (Direct & Bloom Filter)
│   └── storage/                   # SSTable implementation
│
├── result/                        # Generated outputs
│   ├── reports/                   # Benchmark results (JSON, TXT)
│   ├── sample.sst                 # Sample SSTable file (~150KB)
│   └── sample.sst.bf              # Bloom Filter file (~1KB)
│
└── README.md                      # This file
```

## Demo Scenarios

### Scenario 1: Quick Demo (demo_benchmark.py)
- **Total Queries**: 1,000
- **Distribution**: 30% positive / 70% negative
- **Runtime**: ~5-10 seconds
- **Output**: Console metrics + TXT report

**Metrics Displayed:**
- I/O Performance (blocks read, blocks saved, I/O reduction %)
- Latency (average, p50, p95)
- Memory Efficiency (Bloom Filter size, FPR)
- Overall speedup

### Scenario 2: Comprehensive Benchmark (comprehensive_benchmark.py)
- **Total Experiments**: 7 different workload scenarios
- **Runtime**: ~1-2 minutes
- **Output**: Console summary table + JSON report

**Experiments Included:**

| Experiment | Positive | Negative | Total | Description |
|------------|----------|----------|-------|-------------|
| Baseline | 30% | 70% | 1000 | Standard workload |
| Balanced | 50% | 50% | 1000 | Equal distribution |
| High Negative | 10% | 90% | 1000 | Best case for Bloom Filter |
| High Positive | 70% | 30% | 1000 | Worst case for Bloom Filter |
| Large Scale | 30% | 70% | 2000 | Scalability test |
| No I/O Simulation | 30% | 70% | 1000 | Pure algorithm performance |
| Very Low Positive | 5% | 95% | 1000 | Extreme best case |

## Getting Started

**Prerequisites**: Python 3.7+ (uses only standard library, no external packages required)

### 1. Run Quick Demo

```bash
python scripts/demo_benchmark.py
```

**Results saved to**: `result/reports/demo_benchmark_report.txt`

### 2. Run Comprehensive Benchmark

```bash
python scripts/comprehensive_benchmark.py
```

**Results saved to**: `result/reports/comprehensive_benchmark_YYYYMMDD_HHMMSS.json`

### 3. Configuration (Optional)

Edit `src/config/config.py` to customize benchmark parameters:

```python
# Query distribution
DEMO_POSITIVE_QUERIES = 300  # Number of positive queries
DEMO_NEGATIVE_QUERIES = 700  # Number of negative queries

# Bloom Filter parameters
EXPECTED_FPR = 0.01  # Target false positive rate (1%)

# I/O simulation
SIMULATE_IO = True   # Enable/disable I/O latency simulation
IO_DELAY_MS = 3.0    # Simulated disk I/O delay per block (ms)
```
