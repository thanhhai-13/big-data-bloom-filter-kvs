import random
import os
from typing import List
from .data_type import SSTEntryType
from .file_utils import SSTFileWriter

# Import configuration
try:
    from config.config import SSTConfig, BloomConfig, get_bloom_items
except ImportError:
    # Fallback for when running from different contexts
    import sys

    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from config.config import SSTConfig, BloomConfig, get_bloom_items


def create_sample_sstable(out_dir: str = "result") -> List[str]:
    """Create a sample SSTable with realistic legitimate URLs and return the keys

    Args:
        out_dir: directory to write sample files (defaults to 'result')
    """
    from dataset.dataset_generator import DatasetGenerator

    print("=" * 60)
    print("Creating SSTable with Realistic Legitimate URLs")
    print("=" * 60)

    # Initialize dataset generator
    generator = DatasetGenerator()

    # Get legitimate domains
    print(f"Getting top {SSTConfig.DOMAIN_COUNT} legitimate domains...")
    domains = generator.download_tranco_list()

    if domains:
        # Limit to configured count
        domains = domains[: SSTConfig.DOMAIN_COUNT]
        print(f"Using {len(domains)} domains from Tranco")
    else:
        # Fallback to basic domains
        print("Download failed, using fallback domains")
        domains = ["google.com", "facebook.com", "amazon.com", "microsoft.com", "apple.com"]

    # Generate realistic legitimate URLs (these will be our SSTable keys!)
    print(f"Generating {SSTConfig.ENTRY_COUNT} realistic legitimate URLs...")
    realistic_urls = generator.generate_realistic_urls(domains, SSTConfig.ENTRY_COUNT)

    # Build SSTable data with realistic URLs as keys
    sample_data = []
    for i, url in enumerate(realistic_urls):
        key = url  # Use full URL as key (matches query format!)
        value = f"legitimate_url_metadata_{i}"  # Store metadata as value
        timestamp = SSTConfig.BASE_TIMESTAMP + (i * SSTConfig.TIMESTAMP_INTERVAL)
        sample_data.append((key, value, timestamp))

    print(f"Created {len(sample_data)} entries")
    print(f"Sample keys: {sample_data[0][0]}, {sample_data[1][0]}, ...")

    # Use absolute import within package to be safe when module executed under different contexts
    try:
        from src.filter.bloom_filter import BloomFilter
    except Exception:
        from filter.bloom_filter import BloomFilter

    keys = [item[0] for item in sample_data]
    bloom = BloomFilter(get_bloom_items(), BloomConfig.FALSE_POSITIVE_RATE)
    for key in keys:
        bloom.add(key)

    # Create bloom filter data
    import tempfile
    import os

    temp_bf_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".bf", delete=False) as temp_bf:
            temp_bf_path = temp_bf.name
        bloom.save_to_file(temp_bf_path)
        with open(temp_bf_path, "rb") as f:
            bloom_data = f.read()
    finally:
        if temp_bf_path and os.path.exists(temp_bf_path):
            try:
                os.remove(temp_bf_path)
            except PermissionError:
                pass  # Ignore if can't delete temp file

    # Ensure output directory exists and write files in it
    os.makedirs(out_dir, exist_ok=True)
    sst_path = os.path.join(out_dir, "sample.sst")
    bf_path = os.path.join(out_dir, "sample.sst.bf")

    # Write SSTable into out_dir
    with SSTFileWriter(sst_path) as writer:
        for key, value, timestamp in sample_data:
            writer.add_entry(key, value, timestamp, SSTEntryType.PUT)
        writer.write_sstable(bloom_data)

    # Also save bloom filter separately for compatibility
    bloom.save_to_file(bf_path)

    print("Created sample SSTable with {} entries".format(len(keys)))
    print(f"SSTable file: {sst_path}")
    print(f"Bloom filter file: {bf_path}")

    # For compatibility with older callers expecting keys in cwd, return keys and file paths
    return keys
