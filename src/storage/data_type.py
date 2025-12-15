"""
Data type definitions for SST (Sorted String Table) file format
"""

import struct
from typing import Optional, BinaryIO
from dataclasses import dataclass
from enum import IntEnum


class SSTEntryType(IntEnum):
    """Types of entries in SSTable"""

    PUT = 1
    DELETE = 2
    MERGE = 3


@dataclass
class SSTHeader:
    """SSTable file header structure"""

    magic: bytes = b"SST1"  # Magic number
    version: int = 1  # File format version
    entry_count: int = 0  # Number of entries
    header_size: int = 64  # Size of header in bytes
    data_offset: int = 0  # Offset to data section
    index_offset: int = 0  # Offset to index section
    bloom_offset: int = 0  # Offset to bloom filter section
    reserved: bytes = b"\x00" * 16  # Reserved space (make header 64 bytes total)

    def to_bytes(self) -> bytes:
        """Serialize header to bytes"""
        return (
            self.magic
            + struct.pack("<I", self.version)
            + struct.pack("<Q", self.entry_count)
            + struct.pack("<Q", self.header_size)
            + struct.pack("<Q", self.data_offset)
            + struct.pack("<Q", self.index_offset)
            + struct.pack("<Q", self.bloom_offset)
            + self.reserved
        )

    @classmethod
    def from_bytes(cls, data: bytes) -> "SSTHeader":
        """Deserialize header from bytes"""
        # First, ensure we can read the magic number
        if len(data) < 4:
            raise ValueError("Header data too short")

        magic = data[:4]
        if magic != b"SST1":
            raise ValueError(f"Invalid magic number: {magic}")

        # Now ensure we have the full header data
        if len(data) < 64:
            raise ValueError("Header data too short")

        version = struct.unpack("<I", data[4:8])[0]
        entry_count = struct.unpack("<Q", data[8:16])[0]
        header_size = struct.unpack("<Q", data[16:24])[0]
        data_offset = struct.unpack("<Q", data[24:32])[0]
        index_offset = struct.unpack("<Q", data[32:40])[0]
        bloom_offset = struct.unpack("<Q", data[40:48])[0]
        reserved = data[48:64]

        return cls(
            magic,
            version,
            entry_count,
            header_size,
            data_offset,
            index_offset,
            bloom_offset,
            reserved,
        )


@dataclass
class SSTEntry:
    """Single entry in SSTable"""

    key: str
    value: str
    timestamp: int
    entry_type: SSTEntryType = SSTEntryType.PUT

    def to_bytes(self) -> bytes:
        """Serialize entry to bytes"""
        key_bytes = self.key.encode("utf-8")
        value_bytes = self.value.encode("utf-8")

        return (
            struct.pack("<I", len(key_bytes))
            + key_bytes
            + struct.pack("<I", len(value_bytes))
            + value_bytes
            + struct.pack("<Q", self.timestamp)
            + struct.pack("<B", self.entry_type)
        )

    @classmethod
    def from_bytes(cls, data: bytes) -> "SSTEntry":
        """Deserialize entry from bytes"""
        offset = 0

        # Read key
        key_len = struct.unpack("<I", data[offset : offset + 4])[0]
        offset += 4
        key = data[offset : offset + key_len].decode("utf-8")
        offset += key_len

        # Read value
        value_len = struct.unpack("<I", data[offset : offset + 4])[0]
        offset += 4
        value = data[offset : offset + value_len].decode("utf-8")
        offset += value_len

        # Read timestamp
        timestamp = struct.unpack("<Q", data[offset : offset + 8])[0]
        offset += 8

        # Read entry type
        entry_type = SSTEntryType(struct.unpack("<B", data[offset : offset + 1])[0])

        return cls(key, value, timestamp, entry_type)

    def size(self) -> int:
        """Calculate serialized size of entry"""
        return (
            4 + len(self.key.encode("utf-8")) + 4 + len(self.value.encode("utf-8")) + 8 + 1
        )  # key_len + key + value_len + value + timestamp + type


@dataclass
class SSTIndexEntry:
    """Index entry pointing to data entry"""

    key: str
    offset: int

    def to_bytes(self) -> bytes:
        """Serialize index entry to bytes"""
        key_bytes = self.key.encode("utf-8")
        return struct.pack("<I", len(key_bytes)) + key_bytes + struct.pack("<Q", self.offset)

    @classmethod
    def from_bytes(cls, data: bytes) -> "SSTIndexEntry":
        """Deserialize index entry from bytes"""
        key_len = struct.unpack("<I", data[:4])[0]
        key = data[4 : 4 + key_len].decode("utf-8")
        offset = struct.unpack("<Q", data[4 + key_len : 4 + key_len + 8])[0]
        return cls(key, offset)

    def size(self) -> int:
        """Calculate serialized size of index entry"""
        return 4 + len(self.key.encode("utf-8")) + 8  # key_len + key + offset


class SSTFormat:
    """SSTable file format utilities"""

    @staticmethod
    def write_header(file: BinaryIO, header: SSTHeader):
        """Write header to file"""
        file.write(header.to_bytes())

    @staticmethod
    def read_header(file: BinaryIO) -> SSTHeader:
        """Read header from file"""
        header_data = file.read(64)
        return SSTHeader.from_bytes(header_data)

    @staticmethod
    def write_entry(file: BinaryIO, entry: SSTEntry):
        """Write entry to file"""
        file.write(entry.to_bytes())

    @staticmethod
    def read_entry(file: BinaryIO) -> Optional[SSTEntry]:
        """Read entry from file"""
        # Read key length
        key_len_data = file.read(4)
        if len(key_len_data) < 4:
            return None

        key_len = struct.unpack("<I", key_len_data)[0]

        # Read key
        key_data = file.read(key_len)
        if len(key_data) < key_len:
            return None

        # Read value length
        value_len_data = file.read(4)
        if len(value_len_data) < 4:
            return None

        value_len = struct.unpack("<I", value_len_data)[0]

        # Read value
        value_data = file.read(value_len)
        if len(value_data) < value_len:
            return None

        # Read timestamp
        timestamp_data = file.read(8)
        if len(timestamp_data) < 8:
            return None

        timestamp = struct.unpack("<Q", timestamp_data)[0]

        # Read entry type
        type_data = file.read(1)
        if len(type_data) < 1:
            return None

        entry_type = SSTEntryType(struct.unpack("<B", type_data)[0])

        key = key_data.decode("utf-8")
        value = value_data.decode("utf-8")

        return SSTEntry(key, value, timestamp, entry_type)

    @staticmethod
    def write_index_entry(file: BinaryIO, index_entry: SSTIndexEntry):
        """Write index entry to file"""
        file.write(index_entry.to_bytes())

    @staticmethod
    def read_index_entry(file: BinaryIO) -> Optional[SSTIndexEntry]:
        """Read index entry from file"""
        # Read key length
        key_len_data = file.read(4)
        if len(key_len_data) < 4:
            return None

        key_len = struct.unpack("<I", key_len_data)[0]

        # Read key
        key_data = file.read(key_len)
        if len(key_data) < key_len:
            return None

        # Read offset
        offset_data = file.read(8)
        if len(offset_data) < 8:
            return None

        offset = struct.unpack("<Q", offset_data)[0]
        key = key_data.decode("utf-8")

        return SSTIndexEntry(key, offset)
