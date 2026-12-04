"""
UMAPE: Serialization Module

Implements serialization and deserialization of cryptographic objects
for message transmission and storage.
"""

import struct
from typing import Union, Tuple
import logging

logger = logging.getLogger(__name__)


class UMAPESerializer:
    """
    UMAPE serialization utilities for protocol messages.
    
    Handles:
    - Byte/integer conversions
    - Point serialization (ECC)
    - Message field packing
    """
    
    @staticmethod
    def bytes_to_int(data: bytes, byteorder: str = 'big') -> int:
        """
        Convert bytes to integer.
        
        Args:
            data: Bytes to convert
            byteorder: 'big' (default) or 'little'
            
        Returns:
            Integer value
        """
        return int.from_bytes(data, byteorder=byteorder)
    
    @staticmethod
    def int_to_bytes(value: int, length: int = 32, byteorder: str = 'big') -> bytes:
        """
        Convert integer to bytes.
        
        Args:
            value: Integer to convert
            length: Output length in bytes (default 32)
            byteorder: 'big' (default) or 'little'
            
        Returns:
            Byte representation
            
        Raises:
            ValueError: If value too large for specified length
        """
        if value < 0:
            raise ValueError(f"Cannot convert negative integer {value}")
        
        max_value = (1 << (length * 8)) - 1
        if value > max_value:
            raise ValueError(
                f"Integer {value} too large for {length} bytes "
                f"(max: {max_value})"
            )
        
        return value.to_bytes(length, byteorder=byteorder)
    
    @staticmethod
    def concatenate(*args: Union[bytes, int, str]) -> bytes:
        """
        Concatenate multiple byte/int/str values.
        
        This implements the || operator from the protocol.
        
        Args:
            *args: Variable number of items to concatenate
            
        Returns:
            Concatenated bytes
        """
        result = b""
        for arg in args:
            if isinstance(arg, bytes):
                result += arg
            elif isinstance(arg, int):
                # Convert to 32 bytes
                result += UMAPESerializer.int_to_bytes(arg, 32)
            elif isinstance(arg, str):
                result += arg.encode('utf-8')
            else:
                raise TypeError(f"Cannot concatenate type {type(arg)}")
        
        return result
    
    @staticmethod
    def xor(data1: bytes, data2: bytes, pad_length: int = None) -> bytes:
        """
        XOR two byte strings.
        
        Implements the ⊕ operator from the protocol.
        
        Args:
            data1: First byte string
            data2: Second byte string
            pad_length: If specified, pad shorter string to this length
            
        Returns:
            XORed result
        """
        if pad_length is None:
            pad_length = max(len(data1), len(data2))
        
        # Pad both to same length
        d1 = data1.ljust(pad_length, b'\x00')
        d2 = data2.ljust(pad_length, b'\x00')
        
        return bytes(a ^ b for a, b in zip(d1, d2))
    
    @staticmethod
    def pack_timestamp(timestamp: float) -> bytes:
        """
        Pack a timestamp (float seconds since epoch) to bytes.
        
        Uses 8-byte double format.
        
        Args:
            timestamp: Unix timestamp as float
            
        Returns:
            8-byte packed timestamp
        """
        return struct.pack('d', timestamp)
    
    @staticmethod
    def unpack_timestamp(data: bytes) -> float:
        """
        Unpack a timestamp from bytes.
        
        Args:
            data: 8-byte packed timestamp
            
        Returns:
            Unix timestamp as float
            
        Raises:
            ValueError: If data length is not 8 bytes
        """
        if len(data) != 8:
            raise ValueError(f"Timestamp must be 8 bytes, got {len(data)}")
        
        return struct.unpack('d', data)[0]
    
    @staticmethod
    def pack_message(message_dict: dict) -> bytes:
        """
        Pack a protocol message dict into bytes.
        
        Serializes all message fields into a byte stream.
        This is a utility; actual message packing depends on message format.
        
        Args:
            message_dict: Dictionary of message fields
            
        Returns:
            Packed message bytes
        """
        # For now, return JSON-like representation
        # In production, use a proper message format (e.g., protobuf)
        import json
        
        # Convert non-serializable types
        serializable = {}
        for key, value in message_dict.items():
            if isinstance(value, bytes):
                serializable[key] = ("bytes", value.hex())
            elif isinstance(value, (int, float, str)):
                serializable[key] = value
            else:
                serializable[key] = str(value)
        
        return json.dumps(serializable).encode('utf-8')
    
    @staticmethod
    def unpack_message(data: bytes) -> dict:
        """
        Unpack a protocol message from bytes.
        
        Args:
            data: Packed message bytes
            
        Returns:
            Message dictionary
        """
        import json
        
        message_dict = json.loads(data.decode('utf-8'))
        
        # Convert back hex bytes
        for key, value in message_dict.items():
            if isinstance(value, dict) and value.get(0) == "bytes":
                message_dict[key] = bytes.fromhex(value[1])
        
        return message_dict
    
    @staticmethod
    def canonical_identity(identifier: str, expected_length: int = 32) -> bytes:
        """
        Convert identifier to canonical bytes form with strict length validation.
        
        This function ensures consistent identity encoding across the protocol,
        following the paper's model for UID_k encoding.
        
        From paper: UID_k is treated as a 32-byte identifier.
        
        IMPORTANT: This function enforces strict length requirements to prevent
        collisions where two different identifiers might produce the same canonical
        form through truncation.
        
        Args:
            identifier: String identifier (e.g., "uav_001", "vehicle_001")
            expected_length: Expected byte length after encoding (default 32)
        
        Returns:
            Bytes of exactly expected_length
        
        Raises:
            ValueError: If identifier exceeds expected_length after encoding
        """
        # Encode identifier to bytes
        encoded = identifier.encode('utf-8')
        
        if len(encoded) == expected_length:
            # Perfect fit - no loss of information
            return encoded
        elif len(encoded) < expected_length:
            # Pad with zeros to reach expected length
            # Padding is safe: we're only adding information
            return encoded.ljust(expected_length, b'\x00')
        else:
            # Identifier is too long - REJECT to prevent collision attacks
            # Two different identifiers must not produce the same canonical form
            raise ValueError(
                f"Identifier '{identifier}' exceeds maximum length. "
                f"Encoded to {len(encoded)} bytes, expected at most {expected_length}. "
                f"To avoid collisions, identifiers longer than {expected_length} bytes "
                f"are not permitted. Use shorter identifier names."
            )
    
    @staticmethod
    def validate_field_length(data: bytes, expected_length: int, field_name: str = "field") -> None:
        """
        Validate that a field has the expected length.
        
        Args:
            data: Field data
            expected_length: Expected length in bytes
            field_name: Name of field (for error messages)
            
        Raises:
            ValueError: If length mismatch
        """
        if len(data) != expected_length:
            raise ValueError(
                f"{field_name} has incorrect length: "
                f"got {len(data)} bytes, expected {expected_length}"
            )


# Test/demonstration
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    ser = UMAPESerializer()
    
    # Test 1: Bytes/int conversion
    print("\n=== Test 1: Bytes/int conversion ===")
    value = 12345
    b = ser.int_to_bytes(value, 32)
    value_restored = ser.bytes_to_int(b)
    print(f"Original: {value}, Restored: {value_restored}, Match: {value == value_restored}")
    
    # Test 2: Concatenation
    print("\n=== Test 2: Concatenation ===")
    concat = ser.concatenate(b"hello", b"world", 42)
    print(f"Concatenation length: {len(concat)} bytes")
    
    # Test 3: XOR
    print("\n=== Test 3: XOR operation ===")
    data1 = b"test123"
    data2 = b"password"
    xor_result = ser.xor(data1, data2, 32)
    print(f"XOR result length: {len(xor_result)} bytes")
    
    # Test 4: Timestamp
    print("\n=== Test 4: Timestamp ===")
    import time
    now = time.time()
    packed = ser.pack_timestamp(now)
    unpacked = ser.unpack_timestamp(packed)
    print(f"Original: {now}, Unpacked: {unpacked}, Diff: {abs(now - unpacked):.6f}s")
    
    print("\n✓ All serialization tests completed")
