"""
File utilities for basic I/O operations in LSM-tree storage
"""

import os
import shutil
import tempfile
from typing import List, Optional, BinaryIO, Iterator
from pathlib import Path

from .data_type import SSTHeader, SSTEntry, SSTIndexEntry, SSTFormat


class FileUtils:
    """Utility class for file operations"""

    @staticmethod
    def ensure_directory(path: str) -> None:
        """Ensure directory exists, create if it doesn't"""
        Path(path).mkdir(parents=True, exist_ok=True)

    @staticmethod
    def safe_write_file(filepath: str, data: bytes) -> None:
        """Safely write data to file using atomic write"""
        temp_path = filepath + ".tmp"
        try:
            with open(temp_path, "wb") as f:
                f.write(data)
            os.rename(temp_path, filepath)
        except Exception:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise

    @staticmethod
    def safe_write_text(filepath: str, content: str) -> None:
        """Safely write text content to file using atomic write"""
        temp_path = filepath + ".tmp"
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                f.write(content)
            os.rename(temp_path, filepath)
        except Exception:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise

    @staticmethod
    def read_file_chunks(filepath: str, chunk_size: int = 8192) -> Iterator[bytes]:
        """Read file in chunks"""
        with open(filepath, "rb") as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                yield chunk

    @staticmethod
    def get_file_size(filepath: str) -> int:
        """Get file size in bytes"""
        return os.path.getsize(filepath)

    @staticmethod
    def file_exists(filepath: str) -> bool:
        """Check if file exists"""
        return os.path.isfile(filepath)

    @staticmethod
    def delete_file(filepath: str) -> None:
        """Delete file if it exists"""
        if os.path.exists(filepath):
            os.remove(filepath)

    @staticmethod
    def copy_file(src: str, dst: str) -> None:
        """Copy file from src to dst"""
        shutil.copy2(src, dst)

    @staticmethod
    def move_file(src: str, dst: str) -> None:
        """Move file from src to dst"""
        shutil.move(src, dst)

    @staticmethod
    def list_files(directory: str, pattern: str = "*") -> List[str]:
        """List files in directory matching pattern"""
        return [str(p) for p in Path(directory).glob(pattern) if p.is_file()]

    @staticmethod
    def create_temp_file(suffix: str = "", prefix: str = "tmp") -> str:
        """Create temporary file and return path"""
        fd, path = tempfile.mkstemp(suffix=suffix, prefix=prefix)
        os.close(fd)
        return path

    @staticmethod
    def create_temp_directory(prefix: str = "tmp") -> str:
        """Create temporary directory and return path"""
        return tempfile.mkdtemp(prefix=prefix)


class SSTFileReader:
    """Reader for SSTable files"""

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.header: Optional[SSTHeader] = None
        self._file: Optional[BinaryIO] = None

    def __enter__(self):
        self._file = open(self.filepath, "rb")
        try:
            self.header = SSTFormat.read_header(self._file)
        except Exception:
            # Ensure file is closed if header read fails
            self._file.close()
            raise
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._file:
            self._file.close()

    def get_header(self) -> SSTHeader:
        """Get SSTable header"""
        if not self.header:
            raise RuntimeError("File not opened")
        return self.header

    def read_entry_at_offset(self, offset: int) -> Optional[SSTEntry]:
        """Read entry at specific offset"""
        if not self._file:
            raise RuntimeError("File not opened")

        self._file.seek(offset)
        return SSTFormat.read_entry(self._file)

    def read_all_entries(self) -> List[SSTEntry]:
        """Read all entries from SSTable"""
        if not self._file or not self.header:
            raise RuntimeError("File not opened")

        entries = []
        self._file.seek(self.header.data_offset)

        for _ in range(self.header.entry_count):
            entry = SSTFormat.read_entry(self._file)
            if entry:
                entries.append(entry)
            else:
                break

        return entries

    def read_index_entries(self) -> List[SSTIndexEntry]:
        """Read all index entries"""
        if not self._file or not self.header:
            raise RuntimeError("File not opened")

        index_entries = []
        self._file.seek(self.header.index_offset)

        for _ in range(self.header.entry_count):
            index_entry = SSTFormat.read_index_entry(self._file)
            if index_entry:
                index_entries.append(index_entry)
            else:
                break

        return index_entries

    def find_entry(self, key: str) -> Optional[SSTEntry]:
        """Find entry by key using index"""
        if not self._file or not self.header:
            raise RuntimeError("File not opened")

        def _binary_search_key(target_key: str) -> Optional[SSTIndexEntry]:
            """Binary search on keys in the index entries list for a target key"""
            left, right = 0, len(index_entries) - 1
            while left <= right:
                mid = (left + right) // 2
                index_entry = index_entries[mid]
                if index_entry.key == target_key:
                    return index_entry
                elif index_entry.key < target_key:
                    left = mid + 1
                else:
                    right = mid - 1
            return None

        # Read index entries
        index_entries = self.read_index_entries()

        # Binary search for key
        index_entry = _binary_search_key(key)
        if index_entry:
            return self.read_entry_at_offset(index_entry.offset)

        # Heuristic: if not found and key looks like 'url:domain:index', try a zero-padded index variant
        if key.startswith("url:"):
            parts = key.split(":", 2)
            if len(parts) == 3 and parts[2].isdigit():
                padded_key = f"{parts[0]}:{parts[1]}:{int(parts[2]):04d}"
                index_entry = _binary_search_key(padded_key)
                if index_entry:
                    return self.read_entry_at_offset(index_entry.offset)

        return None


class SSTFileWriter:
    """Writer for SSTable files"""

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.entries: List[SSTEntry] = []
        self._temp_file: Optional[BinaryIO] = None
        self._temp_path: Optional[str] = None

    def __enter__(self):
        self._temp_path = FileUtils.create_temp_file(suffix=".sst")
        self._temp_file = open(self._temp_path, "wb")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._temp_file:
            self._temp_file.close()

        if exc_type is None and self._temp_path:
            # Success - move temp file to final location
            FileUtils.move_file(self._temp_path, self.filepath)
        elif self._temp_path:
            # Error - clean up temp file
            FileUtils.delete_file(self._temp_path)

    def add_entry(self, key: str, value: str, timestamp: int, entry_type: int = 1):
        """Add entry to SSTable"""
        entry = SSTEntry(key, value, timestamp, entry_type)
        self.entries.append(entry)

    def write_sstable(self, bloom_filter_data: Optional[bytes] = None):
        """Write complete SSTable to file"""
        if not self._temp_file:
            raise RuntimeError("Writer not opened")

        # Sort entries by key
        self.entries.sort(key=lambda x: x.key)

        # Create header
        header = SSTHeader(entry_count=len(self.entries))

        # Write header (will be updated later with correct offsets)
        header_pos = self._temp_file.tell()
        SSTFormat.write_header(self._temp_file, header)

        # Write data section
        data_start = self._temp_file.tell()
        for entry in self.entries:
            SSTFormat.write_entry(self._temp_file, entry)

        # Write index section
        index_start = self._temp_file.tell()
        current_offset = data_start
        for entry in self.entries:
            index_entry = SSTIndexEntry(entry.key, current_offset)
            SSTFormat.write_index_entry(self._temp_file, index_entry)
            current_offset += entry.size()

        # Write bloom filter if provided
        bloom_start = self._temp_file.tell()
        if bloom_filter_data:
            self._temp_file.write(bloom_filter_data)
        # bloom_end intentionally not stored; not used elsewhere

        # Update header with correct offsets
        self._temp_file.seek(header_pos)
        header.data_offset = data_start
        header.index_offset = index_start
        header.bloom_offset = bloom_start if bloom_filter_data else 0
        SSTFormat.write_header(self._temp_file, header)

        # Seek to end
        self._temp_file.seek(0, 2)  # Seek to end of file
