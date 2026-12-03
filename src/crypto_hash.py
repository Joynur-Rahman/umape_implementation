"""
UMAPE: Hashing Module

Implements cryptographic hash operations as specified in the protocol.
"""

import hashlib
from typing import Union
import logging

logger = logging.getLogger(__name__)


class UMAPEHash:
    """
    UMAPE hash operations.
    
    Hash function h(·) is SHA-256 as specified in the paper.
    Supports variable-length concatenation.
    """
    
    def __init__(self):
        """Initialize hash module."""
        self.hash_algo = hashlib.sha256
        self.output_size = 32  # SHA-256 produces 32 bytes
        logger.info("UMAPE Hash module initialized (SHA-256)")
    
    def hash(self, *args: Union[bytes, int]) -> bytes:
        """
        Compute h(arg1 || arg2 || ... || argN) where || is concatenation.
        
        This is the core hash operation h(·) used throughout UMAPE.
        
        Args:
            *args: Variable number of byte strings or integers to hash
            
        Returns:
            32-byte SHA-256 hash digest
        """
        # Concatenate all arguments
        message = b""
        for arg in args:
            if isinstance(arg, bytes):
                message += arg
            elif isinstance(arg, int):
                # Convert int to 32 bytes (big-endian)
                message += arg.to_bytes(32, byteorder='big')
            elif isinstance(arg, str):
                message += arg.encode('utf-8')
            else:
                raise TypeError(f"Unsupported type for hashing: {type(arg)}")
        
        # Compute hash
        digest = self.hash_algo(message).digest()
        
        if len(digest) != self.output_size:
            raise RuntimeError(f"Hash output size mismatch: got {len(digest)}, expected {self.output_size}")
        
        return digest
    
    def hash_to_int(self, *args) -> int:
        """
        Compute hash and convert result to integer.
        
        Args:
            *args: Arguments to hash
            
        Returns:
            Hash digest as integer (big-endian)
        """
        digest = self.hash(*args)
        return int.from_bytes(digest, byteorder='big')
    
    def hash_to_scalar(self, *args) -> int:
        """
        Compute hash and convert to scalar modulo curve order.
        
        For NIST P-256, reduces the hash value modulo the curve order.
        
        Args:
            *args: Arguments to hash
            
        Returns:
            Hash as scalar in range [0, order-1]
        """
        # NIST P-256 order
        order = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
        
        hash_int = self.hash_to_int(*args)
        return hash_int % order


# Test/demonstration
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    hasher = UMAPEHash()
    
    # Test 1: Basic hash
    print("\n=== Test 1: Basic hash ===")
    h1 = hasher.hash(b"test_data")
    print(f"h(b'test_data'): {h1.hex()}")
    
    # Test 2: Concatenation
    print("\n=== Test 2: Hash concatenation ===")
    h2 = hasher.hash(b"hello", b"world")
    print(f"h(b'hello' || b'world'): {h2.hex()}")
    
    # Test 3: Hash to int
    print("\n=== Test 3: Hash to int ===")
    h3 = hasher.hash_to_int(b"data1", b"data2")
    print(f"h(...) as int: {h3}")
    
    # Test 4: Determinism
    print("\n=== Test 4: Determinism ===")
    h4a = hasher.hash(b"test", 42)
    h4b = hasher.hash(b"test", 42)
    print(f"Same inputs produce same output: {h4a == h4b}")
    
    print("\n✓ All hash tests completed")
