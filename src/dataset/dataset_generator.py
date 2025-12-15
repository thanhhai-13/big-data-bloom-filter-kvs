import csv
import os
from typing import List
import requests
import zipfile
from io import BytesIO, TextIOWrapper
import json
import time


class DatasetGenerator:
    def __init__(self):
        self.positive_urls = []
        self.negative_urls = []

        # Initialize session for downloads
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )

        # Calculate absolute path to data directory
        # src/dataset/dataset_generator.py -> src/dataset -> src -> root -> data
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(current_dir))
        self.data_dir = os.path.join(project_root, "data")

    def load_csv_data(self, file_path: str, column_index: int, max_rows: int = None) -> List[str]:
        """Load data from a specific column in a CSV file
        
        Args:
            file_path: Path to CSV file
            column_index: Column index to extract (0-based)
            max_rows: Maximum number of rows to load (None = load all)
        """
        data = []
        if not os.path.exists(file_path):
            print(f"Error: File not found: {file_path}")
            return []

        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                reader = csv.reader(f)
                for i, row in enumerate(reader):
                    if max_rows and i >= max_rows:
                        break  # Stop after max_rows
                    if row and len(row) > column_index:
                        data.append(row[column_index].strip())
            
            if max_rows:
                print(f"Loaded {len(data)} entries (limited to {max_rows}) from {os.path.basename(file_path)}")
            else:
                print(f"Loaded {len(data)} entries from {os.path.basename(file_path)}")
            return data
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
            return []

    def generate_realistic_urls(self, domains: List[str], count: int) -> List[str]:
        """Generate realistic URLs from domain list"""
        import random

        base_paths = [
            "/",
            "/home",
            "/search",
            "/products",
            "/services",
            "/blog",
            "/news",
            "/about",
            "/contact",
            "/support",
            "/login",
            "/register",
            "/account",
            "/cart",
            "/checkout",
            "/api/v1",
            "/api/v2",
            "/docs",
            "/help",
            "/faq",
        ]

        extensions = [
            "",
            ".html",
            ".php",
            ".aspx",
            ".jsp",
            ".json",
            ".xml",
            ".pdf",
            ".doc",
        ]
        params = [
            "id",
            "page",
            "category",
            "sort",
            "filter",
            "q",
            "lang",
            "ref",
            "source",
            "utm_source",
        ]
        param_values = [
            "1",
            "2",
            "all",
            "latest",
            "popular",
            "desc",
            "asc",
            "true",
            "false",
            "default",
        ]
        subdomains = [
            "",
            "www.",
            "api.",
            "blog.",
            "shop.",
            "dev.",
            "staging.",
            "test.",
            "m.",
            "support.",
        ]

        urls = []
        if not domains:
            return []

        for _ in range(count):
            # Use Pareto distribution to simulate popularity (80/20 rule)
            # Most traffic goes to a few popular domains
            domain_idx = min(
                len(domains) - 1,
                int(abs(random.paretovariate(1)) % max(1, min(len(domains), 10000))),
            )
            domain = domains[domain_idx]

            path_parts = []
            base_path = random.choice(base_paths)
            path_parts.append(base_path)

            if random.random() < 0.3:
                path_parts.append(random.choice(base_paths[1:]))

            path_parts.append(random.choice(extensions))
            path = "".join(path_parts)

            if random.random() < 0.5:
                num_params = random.randint(1, 3)
                query_params = []
                used_params = set()

                for _ in range(num_params):
                    param = random.choice(params)
                    if param not in used_params:
                        used_params.add(param)
                        value = random.choice(param_values)
                        query_params.append(f"{param}={value}")

                if query_params:
                    path += "?" + "&".join(query_params)

            protocol = "https://"
            subdomain = random.choice(subdomains)
            url = f"{protocol}{subdomain}{domain}{path}"
            urls.append(url)

        return urls

    def download_tranco_list(self, max_domains: int = None) -> List[str]:
        """Download Tranco top domains list with configurable limit
        
        Args:
            max_domains: Maximum number of domains to return (default: from config)
        """
        # Import config here to avoid circular dependency
        try:
            from config.config import SSTConfig
            if max_domains is None:
                max_domains = SSTConfig.MAX_TRANCO_DOMAINS
        except ImportError:
            if max_domains is None:
                max_domains = 10000  # Fallback default

        url = "https://tranco-list.eu/top-1m.csv.zip"
        try:
            print("Attempting to download Tranco list...")
            r = self.session.get(url, timeout=30)
            r.raise_for_status()
            with zipfile.ZipFile(BytesIO(r.content)) as z:
                with z.open(z.namelist()[0]) as f:
                    reader = csv.reader(TextIOWrapper(f, encoding="utf-8"))
                    domains = [row[1].strip() for row in reader if len(row) > 1]
            
            # Limit to max_domains
            domains = domains[:max_domains]
            print(f"Downloaded {len(domains)} domains from Tranco (limited to {max_domains})")
            return domains
        except Exception as e:
            print(f"Error downloading Tranco list: {e}")
            return []

    def download_urlhaus(self) -> List[str]:
        """Download phishing URLs from URLhaus"""

        cache_file = os.path.join(self.data_dir, "urlhaus_cache.json")
        feed_url = "https://urlhaus.abuse.ch/downloads/csv/"

        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    cached = json.load(f)
                    if time.perf_counter() - cached.get("timestamp", 0) < 24 * 3600:
                        print("Using cached URLhaus data")
                        return cached.get("urls", [])
            except Exception:
                pass

        try:
            print("Attempting to download URLhaus feed...")
            r = self.session.get(feed_url, timeout=60)
            r.raise_for_status()

            # URLhaus returns ZIP file containing csv.txt
            with zipfile.ZipFile(BytesIO(r.content)) as z:
                # File is named csv.txt
                with z.open("csv.txt") as f:
                    content = f.read().decode("utf-8", errors="ignore")

            lines = []
            reader = csv.reader(content.splitlines())
            for row in reader:
                # Skip comment lines and header
                if row and len(row) >= 3 and not row[0].startswith("#"):
                    url = row[2].strip()
                    if url and url.startswith("http"):
                        lines.append(url)

            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump({"timestamp": time.perf_counter(), "urls": lines}, f)
            print(f"Downloaded {len(lines)} URLs from URLhaus")
            return lines
        except Exception as e:
            print(f"URLhaus download error: {e}")
            return []

    def download_phishing_data(self) -> List[str]:
        """Alias for PhishTank/URLhaus data fetching for compatibility

        Some tests and code expect a method named 'download_phishing_data'.
        Provide a compatibility wrapper to the current URLhaus implementation.
        """
        # By default, avoid using remote PhishTank/URLhaus data to ensure tests
        # run consistently in offline or restricted environments. To enable
        # remote fetching set environment variable USE_PHISHTANK_REMOTE=1.
        use_remote = os.getenv("USE_PHISHTANK_REMOTE", "0") == "1"
        if not use_remote:
            return []

        urls = self.download_urlhaus()
        # Normalize to https
        return [u.replace("http://", "https://") for u in urls]

    def process_datasets(self, pos_count: int, neg_count: int):
        """
        Process and categorize datasets into positive and negative URLs

        Args:
            pos_count: Number of positive (legitimate) URLs to generate
            neg_count: Number of negative (phishing) URLs to generate
        """
        # === POSITIVE URLs (Legitimate) ===
        print("Getting legitimate domains...")
        # 1. Try downloading Tranco
        legitimate_domains = self.download_tranco_list()

        # 2. Fallback to local legit.csv
        if not legitimate_domains:
            print("Downloading failed. Falling back to local legit.csv...")
            legit_path = os.path.join(self.data_dir, "legit.csv")
            legitimate_domains = self.load_csv_data(legit_path, 1)

        print(f"Generating {pos_count} legitimate URLs...")
        if legitimate_domains:
            self.positive_urls = self.generate_realistic_urls(
                legitimate_domains, pos_count
            )
        else:
            print(
                "Warning: No legitimate domains found in download or local file. "
                "Using minimal fallback."
            )
            self.positive_urls = self.generate_realistic_urls(
                ["example.com"], pos_count
            )

        # === NEGATIVE URLs (Phishing) ===
        print("Getting phishing URLs...")
        # 1. Try downloading URLhaus
        phishing_urls = self.download_urlhaus()

        # 2. Fallback to local phising.csv
        if not phishing_urls:
            print("Downloading failed. Falling back to local phising.csv...")
            phising_path = os.path.join(self.data_dir, "phising.csv")
            phishing_urls = self.load_csv_data(phising_path, 1)

        # Normalize phishing URLs to https to avoid mixed-scheme issues in tests
        normalized_phishing = [u.replace("http://", "https://") for u in phishing_urls]

        self.negative_urls = (
            normalized_phishing[:neg_count]
            if len(normalized_phishing) >= neg_count
            else normalized_phishing
        )

        print(f"Processed {len(self.positive_urls)} positive URLs")
        print(f"Processed {len(self.negative_urls)} negative URLs")
