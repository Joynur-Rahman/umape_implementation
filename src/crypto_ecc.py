"""
UMAPE: Elliptic Curve Cryptography Module

Implements genuine ECC operations using NIST P-256 (secp256r1).
Provides:
- Scalar multiplication: k * G
- Point addition: P + Q
- Point multiplication: k * P
- Point serialization/deserialization
- Point validation
- Secure scalar generation

This module replaces all hash-based approximations with real ECC.
"""

import os
import struct
from typing import Tuple, Optional
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.backends import default_backend
import logging

logger = logging.getLogger(__name__)


class ECCPoint:
    """
    Wrapper for elliptic curve points.
    Stores the public key object and provides serialization.
    """
    
    def __init__(self, public_key=None, compressed_bytes=None):
        """
        Initialize ECCPoint.
        
        Args:
            public_key: cryptography.hazmat.primitives.asymmetric.ec.EllipticCurvePublicKey
            compressed_bytes: Pre-computed compressed point bytes (optional)
        """
        self.public_key = public_key
        self._compressed_bytes = compressed_bytes
    
    @property
    def compressed_bytes(self) -> bytes:
        """Get compressed point representation (33 bytes for P-256)."""
        if self._compressed_bytes is None and self.public_key:
            # Encode as compressed point
            self._compressed_bytes = self.public_key.public_bytes(
                encoding=serialization.Encoding.X962,
                format=serialization.PublicFormat.CompressedPoint
            )
        return self._compressed_bytes
    
    @property
    def uncompressed_bytes(self) -> bytes:
        """Get uncompressed point representation (65 bytes for P-256)."""
        if self.public_key:
            return self.public_key.public_bytes(
                encoding=serialization.Encoding.X962,
                format=serialization.PublicFormat.UncompressedPoint
            )
        return None
    
    def __eq__(self, other):
        """Compare two points."""
        if not isinstance(other, ECCPoint):
            return False
        return self.compressed_bytes == other.compressed_bytes
    
    def __repr__(self):
        """String representation."""
        return f"ECCPoint({self.compressed_bytes.hex()[:16]}...)"


class UMAPEECCCrypto:
    """
    UMAPE elliptic curve cryptography using NIST P-256.
    
    Provides all ECC operations needed for the protocol.
    """
    
    def __init__(self):
        """Initialize ECC with NIST P-256 parameters."""
        self.curve = ec.SECP256R1()
        self.backend = default_backend()
        
        # NIST P-256 parameters
        self.p = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
        self.order = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
        
        # Base point G (from NIST spec, stored as compressed)
        self._base_point_compressed = bytes.fromhex(
            "026b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296"
        )
        
        logger.info("UMAPE ECC Crypto initialized with NIST P-256")
    
    @property
    def base_point_G(self) -> ECCPoint:
        """Get the base point G."""
        # Load the compressed point
        try:
            # Use compressed point directly (more reliable)
            public_key = ec.EllipticCurvePublicKey.from_encoded_point(
                self.curve,
                self._base_point_compressed
            )
            return ECCPoint(public_key, self._base_point_compressed)
        except Exception as e:
            logger.error(f"Failed to load base point: {e}")
            raise
    
    def generate_scalar(self) -> int:
        """
        Generate a cryptographically secure random scalar in [1, order-1].
        
        Returns:
            Random scalar as integer
        """
        while True:
            # Generate random bytes
            random_bytes = os.urandom(32)
            scalar = int.from_bytes(random_bytes, byteorder='big')
            
            # Ensure scalar is in valid range [1, order-1]
            scalar = (scalar % (self.order - 1)) + 1
            
            if 1 <= scalar < self.order:
                return scalar
    
    def generate_scalar_bytes(self) -> bytes:
        """
        Generate a cryptographically secure random scalar and return as bytes.
        
        Returns:
            Random scalar as 32-byte big-endian integer
        """
        scalar = self.generate_scalar()
        return scalar.to_bytes(32, byteorder='big')
    
    def scalar_mult_base_point(self, scalar: int) -> ECCPoint:
        """
        Compute P = scalar * G (scalar multiplication with base point).
        
        This is the core operation: k*G where G is the base point.
        
        Args:
            scalar: Integer scalar in [1, order-1]
            
        Returns:
            ECCPoint representing scalar * G
            
        Raises:
            ValueError: If scalar is out of range
        """
        if not (1 <= scalar < self.order):
            raise ValueError(f"Scalar {scalar} out of range [1, {self.order-1}]")
        
        try:
            # Create a private key with the scalar value
            private_key = ec.derive_private_key(scalar, self.curve, self.backend)
            
            # Get the public key (which is scalar * G)
            public_key = private_key.public_key()
            
            return ECCPoint(public_key)
        except Exception as e:
            logger.error(f"Scalar multiplication failed: {e}")
            raise
    
    def scalar_mult_point(self, scalar: int, point: ECCPoint) -> ECCPoint:
        """
        Compute R = scalar * P (scalar multiplication with arbitrary point).
        
        This computes: k*P where P is an arbitrary point and k is a scalar.
        
        Args:
            scalar: Integer scalar in [1, order-1]
            point: ECCPoint to multiply
            
        Returns:
            ECCPoint representing scalar * point
            
        Raises:
            ValueError: If scalar out of range or point invalid
        """
        if not (1 <= scalar < self.order):
            raise ValueError(f"Scalar {scalar} out of range")
        
        if not isinstance(point, ECCPoint) or point.public_key is None:
            raise ValueError("Invalid point")
        
        try:
            # Get point coordinates
            point_numbers = point.public_key.public_numbers()
            
            # Scalar multiplication is equivalent to:
            # Creating a private key with our scalar, then computing
            # (our_scalar * their_point.x, our_scalar * their_point.y)
            # via the ECDH operation or direct scalar mult
            
            # For now, use the cryptography library's support:
            # We simulate this by using ECDH which is scalar mult on the curve
            
            # Note: cryptography library doesn't directly expose point arithmetic
            # We need to implement this using the curve equation or use an alternative
            
            # For NIST P-256, we can use the shared secret generation
            # but that's not ideal. Instead, we'll use a workaround:
            
            # Convert to affine coordinates and manually compute
            x1 = point_numbers.x
            y1 = point_numbers.y
            
            # Point doubling and addition algorithm (binary method)
            result_x = None
            result_y = None
            
            # Binary representation of scalar
            for i in range(self.order.bit_length() - 1, -1, -1):
                # Double
                if result_x is not None:
                    result_x, result_y = self._point_double(result_x, result_y)
                
                # Add if bit is 1
                if (scalar >> i) & 1:
                    if result_x is None:
                        result_x, result_y = x1, y1
                    else:
                        result_x, result_y = self._point_add(
                            result_x, result_y, x1, y1
                        )
            
            if result_x is None:
                # Result is point at infinity (shouldn't happen with valid scalar)
                raise ValueError("Scalar multiplication resulted in point at infinity")
            
            # Convert back to public key
            point_numbers_result = ec.EllipticCurvePublicNumbers(
                result_x, result_y, self.curve
            )
            public_key_result = point_numbers_result.public_key(self.backend)
            
            return ECCPoint(public_key_result)
            
        except Exception as e:
            logger.error(f"Point scalar multiplication failed: {e}")
            raise
    
    def point_add(self, point1: ECCPoint, point2: ECCPoint) -> ECCPoint:
        """
        Compute R = P + Q (point addition).
        
        Args:
            point1: First ECCPoint
            point2: Second ECCPoint
            
        Returns:
            ECCPoint representing point1 + point2
            
        Raises:
            ValueError: If points invalid
        """
        if not isinstance(point1, ECCPoint) or point1.public_key is None:
            raise ValueError("Invalid point1")
        if not isinstance(point2, ECCPoint) or point2.public_key is None:
            raise ValueError("Invalid point2")
        
        try:
            p1_nums = point1.public_key.public_numbers()
            p2_nums = point2.public_key.public_numbers()
            
            x1, y1 = p1_nums.x, p1_nums.y
            x2, y2 = p2_nums.x, p2_nums.y
            
            result_x, result_y = self._point_add(x1, y1, x2, y2)
            
            point_numbers_result = ec.EllipticCurvePublicNumbers(
                result_x, result_y, self.curve
            )
            public_key_result = point_numbers_result.public_key(self.backend)
            
            return ECCPoint(public_key_result)
            
        except Exception as e:
            logger.error(f"Point addition failed: {e}")
            raise
    
    def _point_double(self, x, y) -> Tuple[int, int]:
        """
        Internal: Double a point on NIST P-256 curve.
        Uses: y² = x³ - 3x + b (mod p)
        """
        # NIST P-256 curve parameters
        p = self.p
        a = -3  # Curve equation: y² = x³ - 3x + b
        b = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
        
        # Compute slope: s = (3x² + a) / (2y) mod p
        numerator = (3 * x * x + a) % p
        denominator = (2 * y) % p
        denominator_inv = pow(denominator, -1, p)  # Modular inverse
        s = (numerator * denominator_inv) % p
        
        # Compute result: x' = s² - 2x, y' = s(x - x') - y
        x_new = (s * s - 2 * x) % p
        y_new = (s * (x - x_new) - y) % p
        
        return x_new, y_new
    
    def _point_add(self, x1, y1, x2, y2) -> Tuple[int, int]:
        """
        Internal: Add two points on NIST P-256 curve.
        """
        p = self.p
        
        # Handle point at infinity
        if x1 is None:
            return x2, y2
        if x2 is None:
            return x1, y1
        
        # If same x-coordinate
        if x1 == x2:
            if y1 == y2:
                return self._point_double(x1, y1)
            else:
                # Points are inverses, result is point at infinity
                return None, None
        
        # Compute slope: s = (y2 - y1) / (x2 - x1) mod p
        numerator = (y2 - y1) % p
        denominator = (x2 - x1) % p
        denominator_inv = pow(denominator, -1, p)
        s = (numerator * denominator_inv) % p
        
        # Compute result: x3 = s² - x1 - x2, y3 = s(x1 - x3) - y1
        x_new = (s * s - x1 - x2) % p
        y_new = (s * (x1 - x_new) - y1) % p
        
        return x_new, y_new
    
    def point_from_compressed(self, compressed_bytes: bytes) -> ECCPoint:
        """
        Reconstruct an ECCPoint from compressed bytes (33 bytes for P-256).
        
        Args:
            compressed_bytes: 33-byte compressed point
            
        Returns:
            ECCPoint
            
        Raises:
            ValueError: If point invalid
        """
        if len(compressed_bytes) != 33:
            raise ValueError(f"Compressed point must be 33 bytes, got {len(compressed_bytes)}")
        
        try:
            public_key = ec.EllipticCurvePublicKey.from_encoded_point(
                self.curve, compressed_bytes
            )
            # Don't cache the input bytes - let the property regenerate from public_key
            # to ensure consistency
            return ECCPoint(public_key, None)
        except Exception as e:
            logger.error(f"Failed to load point from compressed bytes: {e}")
            raise ValueError(f"Invalid compressed point: {e}")
    
    def point_from_uncompressed(self, uncompressed_bytes: bytes) -> ECCPoint:
        """
        Reconstruct an ECCPoint from uncompressed bytes (65 bytes for P-256).
        
        Args:
            uncompressed_bytes: 65-byte uncompressed point
            
        Returns:
            ECCPoint
            
        Raises:
            ValueError: If point invalid
        """
        if len(uncompressed_bytes) != 65:
            raise ValueError(f"Uncompressed point must be 65 bytes, got {len(uncompressed_bytes)}")
        
        try:
            public_key = ec.EllipticCurvePublicKey.from_encoded_point(
                self.curve, uncompressed_bytes
            )
            # Don't cache - let property regenerate
            return ECCPoint(public_key, None)
        except Exception as e:
            logger.error(f"Failed to load point from uncompressed bytes: {e}")
            raise ValueError(f"Invalid uncompressed point: {e}")
    
    def point_is_valid(self, point: ECCPoint) -> bool:
        """
        Validate that a point is on the NIST P-256 curve.
        
        Args:
            point: ECCPoint to validate
            
        Returns:
            True if valid, False otherwise
        """
        if not isinstance(point, ECCPoint) or point.public_key is None:
            return False
        
        try:
            # Try to access the public key - if it's valid, the library accepts it
            _ = point.public_key.public_numbers()
            return True
        except Exception:
            return False
    
    def scalar_to_bytes(self, scalar: int, length: int = 32) -> bytes:
        """
        Convert scalar to bytes.
        
        Args:
            scalar: Integer scalar
            length: Output length in bytes (default 32 for P-256)
            
        Returns:
            Scalar as big-endian bytes
        """
        if scalar < 0 or scalar >= (1 << (length * 8)):
            raise ValueError(f"Scalar out of range for {length} bytes")
        return scalar.to_bytes(length, byteorder='big')
    
    def bytes_to_scalar(self, data: bytes) -> int:
        """
        Convert bytes to scalar.
        
        Args:
            data: Bytes to convert
            
        Returns:
            Scalar as integer
        """
        return int.from_bytes(data, byteorder='big')
    
    def point_to_bytes(self, point: ECCPoint, compressed: bool = True) -> bytes:
        """
        Serialize ECCPoint to bytes.
        
        Args:
            point: ECCPoint to serialize
            compressed: If True, return compressed (33 bytes); if False, uncompressed (65 bytes)
            
        Returns:
            Serialized point bytes
        """
        if compressed:
            return point.compressed_bytes
        else:
            return point.uncompressed_bytes
    
    def bytes_to_point(self, data: bytes) -> ECCPoint:
        """
        Deserialize bytes to ECCPoint.
        
        Args:
            data: Serialized point (33 bytes compressed or 65 bytes uncompressed)
            
        Returns:
            ECCPoint
        """
        if len(data) == 33:
            return self.point_from_compressed(data)
        elif len(data) == 65:
            return self.point_from_uncompressed(data)
        else:
            raise ValueError(f"Invalid point size: {len(data)} bytes")


# Test/demonstration
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    crypto = UMAPEECCCrypto()
    
    # Test 1: Scalar multiplication with base point
    print("\n=== Test 1: Scalar multiplication with base point ===")
    scalar1 = crypto.generate_scalar()
    point1 = crypto.scalar_mult_base_point(scalar1)
    print(f"Scalar: {scalar1}")
    print(f"Point (compressed): {point1.compressed_bytes.hex()}")
    
    # Test 2: Scalar multiplication with arbitrary point
    print("\n=== Test 2: Scalar multiplication with arbitrary point ===")
    scalar2 = crypto.generate_scalar()
    scalar3 = crypto.generate_scalar()
    point2 = crypto.scalar_mult_base_point(scalar2)
    point3 = crypto.scalar_mult_point(scalar3, point2)
    print(f"P = {scalar2} * G")
    print(f"Q = {scalar3} * P")
    print(f"Q (compressed): {point3.compressed_bytes.hex()}")
    
    # Test 3: Point addition
    print("\n=== Test 3: Point addition ===")
    point_a = crypto.scalar_mult_base_point(5)
    point_b = crypto.scalar_mult_base_point(7)
    point_sum = crypto.point_add(point_a, point_b)
    print(f"5*G + 7*G (compressed): {point_sum.compressed_bytes.hex()}")
    
    # Test 4: Serialization/deserialization
    print("\n=== Test 4: Point serialization/deserialization ===")
    original = crypto.scalar_mult_base_point(42)
    compressed = original.compressed_bytes
    restored = crypto.point_from_compressed(compressed)
    print(f"Original == Restored: {original == restored}")
    
    print("\nAll ECC tests completed successfully")
