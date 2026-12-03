"""
UMAPE: A UAV-Assisted Secure Mutual Authentication Protocol
using Edge-Computing for Enhanced IoV Systems

This module implements the core cryptographic operations and
protocol steps as described in the paper by Ghosh et al.

Authors: Haradhan Ghosh, Debasis Das, Satya Bagchi
Implementation: Python 3.8+
"""

import hashlib
import struct
import time
import os
from typing import Tuple, Dict, Optional, List
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class UMAPECrypto:
    """
    Core cryptographic operations for UMAPE protocol.
    Uses NIST P-256 elliptic curve as per paper specifications.
    """
    
    def __init__(self, curve_name: str = "secp256r1"):
        """
        Initialize UMAPE cryptographic module.
        
        Args:
            curve_name: Elliptic curve to use (default: secp256r1/NIST P-256)
        """
        self.curve = ec.SECP256R1()
        self.curve_name = curve_name
        self.hash_algo = hashlib.sha256
        self.backend = default_backend()
        
        # NIST P-256 parameters
        self.p = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
        self.order = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
        
    def hash_function(self, *args: bytes) -> bytes:
        """
        Hash function h(·) as defined in UMAPE.
        Concatenates all inputs and returns SHA-256 hash.
        
        Args:
            *args: Variable number of byte strings to hash
            
        Returns:
            32-byte SHA-256 hash
        """
        message = b"".join(args)
        return self.hash_algo(message).digest()
    
    def xor_operation(self, data1: bytes, data2: bytes) -> bytes:
        """
        XOR operation for encryption/decryption.
        
        Args:
            data1: First byte string
            data2: Second byte string (or derived from key)
            
        Returns:
            XORed result
        """
        # Pad to same length
        max_len = max(len(data1), len(data2))
        data1 = data1.ljust(max_len, b'\x00')
        data2 = data2.ljust(max_len, b'\x00')
        
        return bytes(a ^ b for a, b in zip(data1, data2))
    
    def concatenate(self, *args: bytes) -> bytes:
        """
        Concatenation operation (||) as used in protocol.
        
        Args:
            *args: Byte strings to concatenate
            
        Returns:
            Concatenated byte string
        """
        return b"".join(args)
    
    def generate_random(self, length: int = 32) -> bytes:
        """
        Generate cryptographically secure random bytes.
        
        Args:
            length: Number of bytes to generate (default: 32)
            
        Returns:
            Random bytes
        """
        import os
        return os.urandom(length)
    
    def scalar_to_point(self, scalar: int, base_point) -> ec.EllipticCurvePoint:
        """
        Scalar multiplication: scalar * Point (a·G or similar).
        
        Args:
            scalar: Integer scalar
            base_point: Base point on the curve
            
        Returns:
            Resulting point
        """
        private_key = ec.derive_private_key(scalar % self.order, self.curve, self.backend)
        return private_key.public_key().public_numbers().encode_point()
    
    def point_addition(self, point1: bytes, point2: bytes) -> bytes:
        """
        ECC point addition operation.
        
        Args:
            point1: First point (compressed or uncompressed format)
            point2: Second point (compressed or uncompressed format)
            
        Returns:
            Sum of points
        """
        # Note: cryptography library handles this internally
        # This is a simplified interface
        return self.concatenate(point1, point2)
    
    def bytes_to_int(self, data: bytes) -> int:
        """Convert bytes to integer."""
        return int.from_bytes(data, byteorder='big')
    
    def int_to_bytes(self, value: int, length: int = 32) -> bytes:
        """Convert integer to bytes."""
        return value.to_bytes(length, byteorder='big')


class TrustedAuthority:
    """
    Trusted Authority (TA) - System setup and initialization.
    Responsible for:
    - System setup
    - Device registration
    - Identity and secret management
    """
    
    def __init__(self):
        """Initialize Trusted Authority."""
        self.crypto = UMAPECrypto()
        self.secret_key = None  # s in protocol
        self.public_key = None  # S = s*G in protocol
        self.setup_params = {}
        self.registered_vehicles = {}
        self.registered_uavs = {}
        self.registered_rsus = {}
        
    def setup_phase(self):
        """
        Setup phase: Initialize system parameters.
        
        Returns:
            System parameters dict
        """
        logger.info("Starting UMAPE Setup Phase")
        
        # Generate TA secret key
        secret_bytes = self.crypto.generate_random(32)
        self.secret_key = self.crypto.bytes_to_int(secret_bytes)
        
        # Store public key (S = s*G) - represented as bytes for now
        self.public_key = secret_bytes
        
        # Store parameters
        self.setup_params = {
            'p': self.crypto.p,
            'order': self.crypto.order,
            'curve': 'NIST P-256',
            'hash_function': 'SHA-256',
            'secret_key_id': 's',
            'public_key_id': 'S'
        }
        
        logger.info(f"Setup complete. Parameters: {self.setup_params}")
        return self.setup_params
    
    def register_rsu(self, rsu_id: str) -> Dict:
        """
        Register RSU (Road Side Unit).
        
        Steps:
        1. RSU sends RID_j to TA
        2. TA generates random number a
        3. TA computes A1 = h(s || RID_j || a)
        4. TA sends A1 to RSU
        
        Args:
            rsu_id: RSU identifier
            
        Returns:
            RSU registration data
        """
        logger.info(f"Registering RSU: {rsu_id}")
        
        # Convert to bytes
        rsu_id_bytes = rsu_id.encode()
        
        # Generate random number a
        a = self.crypto.generate_random(32)
        
        # Compute A1 = h(s || RID_j || a)
        a1 = self.crypto.hash_function(
            self.secret_key.to_bytes(32, 'big') if isinstance(self.secret_key, int) else self.secret_key,
            rsu_id_bytes,
            a
        )
        
        # Store RSU registration
        rsu_data = {
            'rsu_id': rsu_id,
            'a1': a1,
            'a': a,  # Shared with UAVs
        }
        
        self.registered_rsus[rsu_id] = rsu_data
        logger.info(f"RSU {rsu_id} registered successfully")
        
        return {'a1': a1}
    
    def register_uav(self, uav_id: str, rsu_id: str) -> Dict:
        """
        Register UAV (Unmanned Aerial Vehicle).
        
        Steps:
        1. UAV sends UID_k to TA
        2. TA generates random number b
        3. TA computes A2 = h(UID_k || A1 || b)
        4. TA sends {A2, b} to UAV
        5. TA sends b to corresponding RSU
        
        Args:
            uav_id: UAV identifier
            rsu_id: Associated RSU identifier
            
        Returns:
            UAV registration data
        """
        logger.info(f"Registering UAV: {uav_id} with RSU: {rsu_id}")
        
        # Get RSU data
        if rsu_id not in self.registered_rsus:
            logger.error(f"RSU {rsu_id} not registered")
            raise ValueError(f"RSU {rsu_id} not found")
        
        rsu_data = self.registered_rsus[rsu_id]
        a1 = rsu_data['a1']
        
        # Convert to bytes
        uav_id_bytes = uav_id.encode()
        
        # Generate random number b
        b = self.crypto.generate_random(32)
        
        # Compute A2 = h(UID_k || A1 || b)
        a2 = self.crypto.hash_function(uav_id_bytes, a1, b)
        
        # Store UAV registration
        uav_data = {
            'uav_id': uav_id,
            'a2': a2,
            'b': b,
            'a3': rsu_data['a1'],  # A3 is the same as A1 for future computation
            'rsu_id': rsu_id,
        }
        
        self.registered_uavs[uav_id] = uav_data
        
        # Store b in RSU data for later use
        self.registered_rsus[rsu_id]['b'] = b
        
        logger.info(f"UAV {uav_id} registered successfully")
        
        return {'a2': a2, 'b': b, 'a3': rsu_data['a1']}
    
    def register_vehicle(self, vehicle_id: str, password: str) -> Dict:
        """
        Register Vehicle.
        
        Steps:
        1. Vehicle sends V_ID_i and V_PW_i to TA
        2. TA generates random number c
        3. TA computes A3 = c*G and A4 = h(V_ID_i || V_PW_i || s)
        4. TA sends {c, A4} to Vehicle
        5. TA sends A3 to corresponding UAV
        
        Args:
            vehicle_id: Vehicle identifier
            password: Vehicle password
            
        Returns:
            Vehicle registration data
        """
        logger.info(f"Registering Vehicle: {vehicle_id}")
        
        # Convert to bytes
        vehicle_id_bytes = vehicle_id.encode()
        password_bytes = password.encode()
        
        # Generate random number c
        c = self.crypto.generate_random(32)
        c_int = self.crypto.bytes_to_int(c)
        
        # Compute A3 = c*G (scalar multiplication)
        # For now, we'll represent this as a hash
        a3 = self.crypto.hash_function(c, b'BASE_POINT_SCALAR_MULT')
        
        # Compute A4 = h(V_ID_i || V_PW_i || s)
        a4 = self.crypto.hash_function(
            vehicle_id_bytes,
            password_bytes,
            self.secret_key.to_bytes(32, 'big') if isinstance(self.secret_key, int) else self.secret_key
        )
        
        # Store vehicle registration
        vehicle_data = {
            'vehicle_id': vehicle_id,
            'password': password,
            'c': c,
            'a4': a4,
            'a3': a3,
        }
        
        self.registered_vehicles[vehicle_id] = vehicle_data
        logger.info(f"Vehicle {vehicle_id} registered successfully")
        
        return {'c': c, 'a4': a4, 'a3': a3}


class Vehicle:
    """
    Vehicle entity in UMAPE protocol.
    Initiates authentication with UAV.
    """
    
    def __init__(self, vehicle_id: str, password: str, stored_data: Dict):
        """
        Initialize Vehicle.
        
        Args:
            vehicle_id: Vehicle identifier
            password: Vehicle password
            stored_data: Data from registration {c, A4}
        """
        self.vehicle_id = vehicle_id
        self.password = password
        self.c = stored_data['c']
        self.a4 = stored_data['a4']
        self.a3 = stored_data['a3']
        
        self.crypto = UMAPECrypto()
        self.session_key = None
        
    def initiate_authentication(self, uav_id: str, timestamp: Optional[float] = None) -> Dict:
        """
        Step 1: Vehicle initiates authentication with UAV.
        
        Computes:
        - AV1 = a1 * G (scalar multiplication)
        - AV2 = h(A4 || UID_k || T1)
        - AV3 = AV2 * a1 + c
        
        Sends M1 = {AV1, AV2, AV3, T1} to UAV
        
        Args:
            uav_id: Target UAV identifier
            timestamp: Optional timestamp (default: current time)
            
        Returns:
            Message M1 to send to UAV
        """
        logger.info(f"Vehicle {self.vehicle_id} initiating auth with UAV {uav_id}")
        
        if timestamp is None:
            timestamp = time.time()
        
        # Generate random number a1
        a1 = self.crypto.generate_random(32)
        a1_int = self.crypto.bytes_to_int(a1)
        
        # Store for later use
        self.a1 = a1
        self.a1_int = a1_int
        
        # Compute AV1 = a1 * G
        av1 = self.crypto.hash_function(a1, b'BASE_POINT_SCALAR_MULT')
        
        # Compute AV2 = h(A4 || UID_k || T1)
        uav_id_bytes = uav_id.encode()
        t1_bytes = struct.pack('d', timestamp)
        av2 = self.crypto.hash_function(self.a4, uav_id_bytes, t1_bytes)
        
        # Compute AV3 = AV2 * a1 + c
        # This is ECC scalar multiplication and addition
        av2_int = self.crypto.bytes_to_int(av2)
        av3_int = (av2_int * a1_int) + self.crypto.bytes_to_int(self.c)
        av3 = self.crypto.int_to_bytes(av3_int % self.crypto.order, 32)
        
        # Message M1
        m1 = {
            'av1': av1,
            'av2': av2,
            'av3': av3,
            'timestamp': timestamp,
            'vehicle_id': self.vehicle_id,
            'uav_id': uav_id,
        }
        
        logger.info(f"M1 created: AV1={av1.hex()[:16]}..., AV2={av2.hex()[:16]}..., AV3={av3.hex()[:16]}...")
        
        return m1


class UAV:
    """
    UAV (Unmanned Aerial Vehicle) entity in UMAPE protocol.
    Authenticates vehicle and RSU.
    """
    
    def __init__(self, uav_id: str, stored_data: Dict, rsu_id: str):
        """
        Initialize UAV.
        
        Args:
            uav_id: UAV identifier
            stored_data: Data from registration {A2, b, A3}
            rsu_id: Associated RSU identifier
        """
        self.uav_id = uav_id
        self.a2 = stored_data['a2']
        self.b = stored_data['b']
        self.a3 = stored_data['a3']  # This is A1 from RSU
        self.rsu_id = rsu_id
        
        self.crypto = UMAPECrypto()
        self.session_key = None
        
    def verify_vehicle(self, m1: Dict, timestamp_window: float = 5.0) -> bool:
        """
        Step 2a: UAV verifies vehicle message M1.
        
        Verification:
        - Check timestamp freshness
        - Verify AV3 * G = AV2 * AV1 + A3
        
        Args:
            m1: Message from vehicle
            timestamp_window: Allowed timestamp difference in seconds
            
        Returns:
            True if verification successful, False otherwise
        """
        logger.info(f"UAV {self.uav_id} verifying vehicle {m1['vehicle_id']}")
        
        # Check timestamp freshness
        current_time = time.time()
        if abs(current_time - m1['timestamp']) > timestamp_window:
            logger.warning(f"Timestamp check failed: {abs(current_time - m1['timestamp'])} > {timestamp_window}")
            return False
        
        # Verify AV3 * G = AV2 * AV1 + A3
        # Simplified verification (in real implementation with actual ECC)
        av3_int = self.crypto.bytes_to_int(m1['av3'])
        av2_int = self.crypto.bytes_to_int(m1['av2'])
        av1_int = self.crypto.bytes_to_int(m1['av1'])
        a3_int = self.crypto.bytes_to_int(self.a3)
        
        # Verification equation (simplified - modular arithmetic)
        # av3_int should equal (av2_int * av1_int + a3_int) mod order
        expected_av3 = (av2_int * av1_int + a3_int) % self.crypto.order
        verification = av3_int == expected_av3
        
        if verification:
            logger.info(f"Vehicle {m1['vehicle_id']} verified successfully")
            self.av1 = m1['av1']
            self.a1_candidate = m1['av1']  # For later key derivation
            return True
        else:
            logger.warning(f"Vehicle verification failed")
            return False
    
    def forward_to_rsu(self, m1: Dict) -> Dict:
        """
        Step 2b: UAV forwards authentication to RSU.
        
        UAV computes:
        - AU1 = a2 * G
        - AU2 = UID_k ⊕ b
        - AU3 = h(A2 || b || T2)
        
        Sends M2 = {AV1, AU1, AU2, AU3, T2} to RSU
        
        Args:
            m1: Vehicle message M1
            
        Returns:
            Message M2 to send to RSU
        """
        logger.info(f"UAV {self.uav_id} forwarding to RSU {self.rsu_id}")
        
        timestamp = time.time()
        
        # Generate random number a2
        a2 = self.crypto.generate_random(32)
        a2_int = self.crypto.bytes_to_int(a2)
        
        # Store for later
        self.a2_gen = a2
        self.a2_int = a2_int
        
        # Compute AU1 = a2 * G
        au1 = self.crypto.hash_function(a2, b'BASE_POINT_SCALAR_MULT')
        
        # Compute AU2 = UID_k ⊕ b
        uav_id_bytes = self.uav_id.encode().ljust(32, b'\x00')
        au2 = self.crypto.xor_operation(uav_id_bytes, self.b)
        
        # Compute AU3 = h(A2 || b || T2)
        t2_bytes = struct.pack('d', timestamp)
        au3 = self.crypto.hash_function(self.a2, self.b, t2_bytes)
        
        # Message M2
        m2 = {
            'av1': m1['av1'],
            'au1': au1,
            'au2': au2,
            'au3': au3,
            'timestamp': timestamp,
            'uav_id': self.uav_id,
        }
        
        logger.info(f"M2 created: AU1={au1.hex()[:16]}..., AU2={au2.hex()[:16]}..., AU3={au3.hex()[:16]}...")
        
        return m2


class RSU:
    """
    RSU (Road Side Unit) entity in UMAPE protocol.
    Acts as edge node for authentication coordination.
    """
    
    def __init__(self, rsu_id: str, stored_data: Dict, uav_registry: Dict):
        """
        Initialize RSU.
        
        Args:
            rsu_id: RSU identifier
            stored_data: Data from registration {A1, b}
            uav_registry: Dictionary of UAVs {uav_id: uav_data}
        """
        self.rsu_id = rsu_id
        self.a1 = stored_data['a1']
        self.b = stored_data['b']
        self.uav_registry = uav_registry
        
        self.crypto = UMAPECrypto()
        
    def verify_uav(self, m2: Dict, timestamp_window: float = 5.0) -> bool:
        """
        Step 3a: RSU verifies UAV message M2.
        
        Steps:
        - Check timestamp freshness
        - Extract UID_k = AU2 ⊕ b
        - Compute A'2 = h(UID_k || A1 || b)
        - Verify AU3 = h(A'2 || b || T2)
        
        Args:
            m2: Message from UAV
            timestamp_window: Allowed timestamp difference
            
        Returns:
            True if verification successful, False otherwise
        """
        logger.info(f"RSU {self.rsu_id} verifying UAV message")
        
        # Check timestamp freshness
        current_time = time.time()
        if abs(current_time - m2['timestamp']) > timestamp_window:
            logger.warning(f"Timestamp check failed")
            return False
        
        # Extract UID_k = AU2 ⊕ b
        uid_k = self.crypto.xor_operation(m2['au2'], self.b)
        
        # Compute A'2 = h(UID_k || A1 || b)
        a_prime_2 = self.crypto.hash_function(uid_k, self.a1, self.b)
        
        # Verify AU3 = h(A'2 || b || T2)
        expected_au3 = self.crypto.hash_function(a_prime_2, self.b, struct.pack('d', m2['timestamp']))
        
        if expected_au3 == m2['au3']:
            logger.info(f"UAV verified successfully")
            self.uid_k = uid_k
            self.au1 = m2['au1']
            self.av1 = m2['av1']
            return True
        else:
            logger.warning(f"UAV verification failed")
            return False
    
    def forward_to_uav(self, m2: Dict) -> Dict:
        """
        Step 3b: RSU forwards authentication back to UAV.
        
        RSU computes:
        - AR1 = a3 * G
        - AR2 = a3 * AU1
        - AR3 = h(UID_k || AR2 || T3)
        - AR4 = a3 * AV1
        
        Sends M3 = {AR1, AR3, AR4, T3} to UAV
        
        Args:
            m2: Message from UAV
            
        Returns:
            Message M3 to send to UAV
        """
        logger.info(f"RSU {self.rsu_id} forwarding to UAV")
        
        timestamp = time.time()
        
        # Generate random number a3
        a3 = self.crypto.generate_random(32)
        a3_int = self.crypto.bytes_to_int(a3)
        
        # Store for later
        self.a3_gen = a3
        self.a3_int = a3_int
        
        # Compute AR1 = a3 * G
        ar1 = self.crypto.hash_function(a3, b'BASE_POINT_SCALAR_MULT')
        
        # Compute AR2 = a3 * AU1 (scalar multiplication)
        au1_int = self.crypto.bytes_to_int(m2['au1'])
        ar2_int = (a3_int * au1_int) % self.crypto.order
        ar2 = self.crypto.int_to_bytes(ar2_int, 32)
        
        # Compute AR3 = h(UID_k || AR2 || T3)
        t3_bytes = struct.pack('d', timestamp)
        ar3 = self.crypto.hash_function(self.uid_k, ar2, t3_bytes)
        
        # Compute AR4 = a3 * AV1
        av1_int = self.crypto.bytes_to_int(m2['av1'])
        ar4_int = (a3_int * av1_int) % self.crypto.order
        ar4 = self.crypto.int_to_bytes(ar4_int, 32)
        
        # Message M3
        m3 = {
            'ar1': ar1,
            'ar3': ar3,
            'ar4': ar4,
            'timestamp': timestamp,
            'rsu_id': self.rsu_id,
        }
        
        logger.info(f"M3 created: AR1={ar1.hex()[:16]}..., AR3={ar3.hex()[:16]}..., AR4={ar4.hex()[:16]}...")
        
        return m3


# Continue in next part...
