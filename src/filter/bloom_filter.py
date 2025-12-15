import hashlib
import struct


class BloomFilter:
    def __init__(self, expected_items: int, fpr: float = 0.01):
        # Calculate optimal parameters
        self.n = expected_items
        self.fpr = fpr
        self.m = self._optimal_bit_array_size(expected_items, fpr)  # bit array size
        self.k = self._optimal_hash_count(self.m, expected_items)  # number of hash functions

        # Initialize bit array
        self.bit_array = bytearray(self.m // 8 + 1)
        self.items_added = 0

    def _optimal_bit_array_size(self, n: int, fpr: float) -> int:
        """m = -(n * ln(fpr)) / (ln(2)^2)"""
        import math

        return int(-(n * math.log(fpr)) / (math.log(2) ** 2))

    def _optimal_hash_count(self, m: int, n: int) -> int:
        """k = (m/n) * ln(2)"""
        import math

        return int((m / n) * math.log(2))

    def _hash(self, item: str, seed: int) -> int:
        """Generate hash using different seeds"""
        hasher = hashlib.md5()
        hasher.update(item.encode("utf-8"))
        hasher.update(struct.pack("<I", seed))
        return int.from_bytes(hasher.digest()[:4], "little") % self.m

    def add(self, item: str):
        """Add item to bloom filter"""
        for i in range(self.k):
            bit_pos = self._hash(item, i)
            byte_pos = bit_pos // 8
            bit_offset = bit_pos % 8
            self.bit_array[byte_pos] |= 1 << bit_offset
        self.items_added += 1

    def contains(self, item: str) -> bool:
        """Check if item might be in set (True = maybe, False = definitely not)"""
        for i in range(self.k):
            bit_pos = self._hash(item, i)
            byte_pos = bit_pos // 8
            bit_offset = bit_pos % 8
            if not (self.bit_array[byte_pos] & (1 << bit_offset)):
                return False
        return True

    def save_to_file(self, filename: str):
        with open(filename, "wb") as f:
            # Header
            f.write(b"BLFR")  # Magic number
            f.write(struct.pack("<I", 1))  # Version
            f.write(struct.pack("<Q", self.m))  # Bit array size
            f.write(struct.pack("<I", self.k))  # Hash function count
            f.write(struct.pack("<Q", self.items_added))  # Items added
            f.write(struct.pack("<f", self.fpr))  # Expected FPR
            # Reserved space
            f.write(b"\x00" * 16)
            # Bit array
            f.write(self.bit_array)

    @classmethod
    def load_from_file(cls, filename: str) -> "BloomFilter":
        """Load bloom filter from .bf file"""
        with open(filename, "rb") as f:
            # Read header
            magic = f.read(4)
            if magic != b"BLFR":
                raise ValueError("Invalid bloom filter file")

            version = struct.unpack("<I", f.read(4))[0]
            if version != 1:
                raise ValueError("Unsupported bloom filter version")
            m = struct.unpack("<Q", f.read(8))[0]
            k = struct.unpack("<I", f.read(4))[0]
            items_added = struct.unpack("<Q", f.read(8))[0]
            fpr = struct.unpack("<f", f.read(4))[0]
            f.read(16)  # Skip reserved

            # Create instance
            bf = cls.__new__(cls)
            bf.m = m
            bf.k = k
            bf.fpr = fpr
            bf.items_added = items_added
            bf.bit_array = bytearray(f.read())

            return bf
