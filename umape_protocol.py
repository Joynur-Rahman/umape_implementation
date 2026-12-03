"""
UMAPE Protocol Implementation - Complete Authentication Flow

This module implements the complete authentication protocol including:
- Steps 4 and 5 (UAV and Vehicle final authentication)
- Session key agreement
- Message verification
"""

import hashlib
import struct
import time
import logging
from typing import Dict, Tuple, Optional
from umape_core import UMAPECrypto, UAV, RSU

logger = logging.getLogger(__name__)


class UMAPEProtocol:
    """
    Complete UMAPE protocol orchestration.
    """
    
    def __init__(self):
        """Initialize UMAPE protocol handler."""
        self.crypto = UMAPECrypto()
        self.session_keys = {}  # Store session keys by entity pair
        
    def step4_uav_authentication(self, uav: UAV, m3: Dict, rsu_id: str) -> Dict:
        """
        Step 4: UAV authenticates RSU and computes session key.
        
        UAV receives M3 from RSU and:
        1. Checks timestamp T3
        2. Computes AR'2 = a2 * AR1
        3. Verifies AR3 = h(UID_k || AR'2 || T3)
        4. Computes session key SKU = h(UID_k || a2 * AV1 || AR4)
        5. Computes AU4 = h(SKU || UID_k || T4)
        
        Sends M4 = {AR1, AU1, AU4, T4} to Vehicle
        
        Args:
            uav: UAV instance
            m3: Message from RSU
            rsu_id: RSU identifier
            
        Returns:
            Dict with M4 message and session key
        """
        logger.info(f"Step 4: UAV {uav.uav_id} authenticating RSU")
        
        timestamp = time.time()
        
        # Check timestamp freshness
        if abs(timestamp - m3['timestamp']) > 5.0:
            logger.error("M3 timestamp check failed")
            raise ValueError("Timestamp verification failed for M3")
        
        # Compute AR'2 = a2 * AR1
        ar1_int = uav.crypto.bytes_to_int(m3['ar1'])
        a2_int = uav.a2_int
        ar_prime_2_int = (a2_int * ar1_int) % uav.crypto.order
        ar_prime_2 = uav.crypto.int_to_bytes(ar_prime_2_int, 32)
        
        # Verify AR3 = h(UID_k || AR'2 || T3)
        t3_bytes = struct.pack('d', m3['timestamp'])
        expected_ar3 = uav.crypto.hash_function(uav.uav_id.encode(), ar_prime_2, t3_bytes)
        
        if expected_ar3 != m3['ar3']:
            logger.error("AR3 verification failed")
            raise ValueError("RSU authentication failed: AR3 mismatch")
        
        logger.info(f"RSU {rsu_id} authenticated by UAV")
        
        # Compute session key SKU = h(UID_k || a2 * AV1 || AR4)
        a2av1_int = (a2_int * uav.crypto.bytes_to_int(uav.av1)) % uav.crypto.order
        a2av1 = uav.crypto.int_to_bytes(a2av1_int, 32)
        
        sk_u = uav.crypto.hash_function(
            uav.uav_id.encode(),
            a2av1,
            m3['ar4']
        )
        
        logger.info(f"Session key SKU computed: {sk_u.hex()[:16]}...")
        
        # Compute AU4 = h(SKU || UID_k || T4)
        t4_bytes = struct.pack('d', timestamp)
        au4 = uav.crypto.hash_function(sk_u, uav.uav_id.encode(), t4_bytes)
        
        # Store session key
        uav.session_key = sk_u
        
        # Message M4
        m4 = {
            'ar1': m3['ar1'],
            'au1': uav.a2_gen,  # AU1 from UAV
            'au4': au4,
            'timestamp': timestamp,
            'uav_id': uav.uav_id,
        }
        
        logger.info(f"M4 created: AU4={au4.hex()[:16]}...")
        
        return {
            'message': m4,
            'session_key_uav': sk_u,
            'rsu_verified': True,
        }
    
    def step5_vehicle_authentication(self, vehicle, m4: Dict, timestamp_window: float = 5.0) -> Dict:
        """
        Step 5: Vehicle authenticates UAV and derives session key.
        
        Vehicle receives M4 from UAV and:
        1. Checks timestamp T4
        2. Computes AR'4 = a1 * AR1
        3. Computes session key SKV = h(UID_k || a1 * AU1 || AR'4)
        4. Verifies AU4 = h(SKV || UID_k || T4)
        
        Args:
            vehicle: Vehicle instance
            m4: Message from UAV
            timestamp_window: Allowed timestamp difference
            
        Returns:
            Dict with authentication result and session key
        """
        logger.info(f"Step 5: Vehicle {vehicle.vehicle_id} authenticating UAV")
        
        current_time = time.time()
        
        # Check timestamp freshness
        if abs(current_time - m4['timestamp']) > timestamp_window:
            logger.error("M4 timestamp check failed")
            raise ValueError("Timestamp verification failed for M4")
        
        # Compute AR'4 = a1 * AR1
        ar1_int = vehicle.crypto.bytes_to_int(m4['ar1'])
        a1_int = vehicle.a1_int
        ar_prime_4_int = (a1_int * ar1_int) % vehicle.crypto.order
        ar_prime_4 = vehicle.crypto.int_to_bytes(ar_prime_4_int, 32)
        
        # Compute session key SKV = h(UID_k || a1 * AU1 || AR'4)
        au1_int = vehicle.crypto.bytes_to_int(m4['au1'])
        a1au1_int = (a1_int * au1_int) % vehicle.crypto.order
        a1au1 = vehicle.crypto.int_to_bytes(a1au1_int, 32)
        
        sk_v = vehicle.crypto.hash_function(
            m4['uav_id'].encode(),
            a1au1,
            ar_prime_4
        )
        
        logger.info(f"Session key SKV computed: {sk_v.hex()[:16]}...")
        
        # Verify AU4 = h(SKV || UID_k || T4)
        t4_bytes = struct.pack('d', m4['timestamp'])
        expected_au4 = vehicle.crypto.hash_function(sk_v, m4['uav_id'].encode(), t4_bytes)
        
        if expected_au4 != m4['au4']:
            logger.error("AU4 verification failed")
            raise ValueError("UAV authentication failed: AU4 mismatch")
        
        logger.info(f"UAV {m4['uav_id']} authenticated by vehicle")
        
        # Store session key
        vehicle.session_key = sk_v
        
        return {
            'authentication_successful': True,
            'session_key_vehicle': sk_v,
            'uav_verified': True,
        }


class ProtocolOrchestrator:
    """
    Orchestrates complete UMAPE authentication protocol.
    Manages all entities and message flows.
    """
    
    def __init__(self):
        """Initialize protocol orchestrator."""
        self.protocol = UMAPEProtocol()
        self.vehicles = {}
        self.uavs = {}
        self.rsus = {}
        self.session_logs = []
        
    def execute_protocol(self, vehicle, uav, rsu, session_id: Optional[str] = None) -> Dict:
        """
        Execute complete UMAPE authentication protocol.
        
        Flow:
        Step 1: Vehicle initiates auth with UAV
        Step 2: UAV verifies vehicle, forwards to RSU
        Step 3: RSU verifies UAV, computes challenge
        Step 4: UAV verifies RSU, computes session key
        Step 5: Vehicle verifies UAV, derives session key
        
        Args:
            vehicle: Vehicle instance
            uav: UAV instance
            rsu: RSU instance
            session_id: Optional session identifier
            
        Returns:
            Dict with protocol execution results
        """
        logger.info("=" * 60)
        logger.info(f"UMAPE Authentication Protocol Execution (Session: {session_id})")
        logger.info("=" * 60)
        
        execution_log = {
            'session_id': session_id or f"{vehicle.vehicle_id}_{uav.uav_id}_{int(time.time())}",
            'vehicle_id': vehicle.vehicle_id,
            'uav_id': uav.uav_id,
            'rsu_id': rsu.rsu_id,
            'steps': {}
        }
        
        try:
            # Step 1: Vehicle initiates
            logger.info("\n--- STEP 1: Vehicle Initiates ---")
            m1 = vehicle.initiate_authentication(uav.uav_id)
            execution_log['steps']['step1'] = {
                'actor': 'Vehicle',
                'action': 'Initiate authentication',
                'timestamp': m1['timestamp'],
            }
            logger.info(f"✓ M1 sent from Vehicle to UAV")
            
            # Step 2a: UAV verifies vehicle
            logger.info("\n--- STEP 2a: UAV Verifies Vehicle ---")
            if not uav.verify_vehicle(m1):
                raise ValueError("Vehicle verification failed at UAV")
            execution_log['steps']['step2a'] = {
                'actor': 'UAV',
                'action': 'Verify vehicle',
                'result': 'Verified',
            }
            logger.info(f"✓ Vehicle verified by UAV")
            
            # Step 2b: UAV forwards to RSU
            logger.info("\n--- STEP 2b: UAV Forwards to RSU ---")
            m2 = uav.forward_to_rsu(m1)
            execution_log['steps']['step2b'] = {
                'actor': 'UAV',
                'action': 'Forward to RSU',
                'timestamp': m2['timestamp'],
            }
            logger.info(f"✓ M2 sent from UAV to RSU")
            
            # Step 3a: RSU verifies UAV
            logger.info("\n--- STEP 3a: RSU Verifies UAV ---")
            if not rsu.verify_uav(m2):
                raise ValueError("UAV verification failed at RSU")
            execution_log['steps']['step3a'] = {
                'actor': 'RSU',
                'action': 'Verify UAV',
                'result': 'Verified',
            }
            logger.info(f"✓ UAV verified by RSU")
            
            # Step 3b: RSU forwards to UAV
            logger.info("\n--- STEP 3b: RSU Forwards to UAV ---")
            m3 = rsu.forward_to_uav(m2)
            execution_log['steps']['step3b'] = {
                'actor': 'RSU',
                'action': 'Forward challenge to UAV',
                'timestamp': m3['timestamp'],
            }
            logger.info(f"✓ M3 sent from RSU to UAV")
            
            # Step 4: UAV authenticates RSU
            logger.info("\n--- STEP 4: UAV Authenticates RSU & Computes Session Key ---")
            step4_result = self.protocol.step4_uav_authentication(uav, m3, rsu.rsu_id)
            m4 = step4_result['message']
            sk_u = step4_result['session_key_uav']
            execution_log['steps']['step4'] = {
                'actor': 'UAV',
                'action': 'Authenticate RSU and compute session key',
                'timestamp': m4['timestamp'],
                'rsu_verified': True,
                'session_key_computed': True,
            }
            logger.info(f"✓ RSU authenticated by UAV")
            logger.info(f"✓ Session Key (UAV): {sk_u.hex()[:32]}...")
            logger.info(f"✓ M4 sent from UAV to Vehicle")
            
            # Step 5: Vehicle authenticates UAV
            logger.info("\n--- STEP 5: Vehicle Authenticates UAV & Derives Session Key ---")
            step5_result = self.protocol.step5_vehicle_authentication(vehicle, m4)
            sk_v = step5_result['session_key_vehicle']
            execution_log['steps']['step5'] = {
                'actor': 'Vehicle',
                'action': 'Authenticate UAV and derive session key',
                'uav_verified': True,
                'session_key_derived': True,
            }
            logger.info(f"✓ UAV authenticated by Vehicle")
            logger.info(f"✓ Session Key (Vehicle): {sk_v.hex()[:32]}...")
            
            # Verify session keys match
            if sk_u == sk_v:
                logger.info(f"\n✓ Session keys match! (SKU == SKV)")
            else:
                logger.warning(f"\n✗ Session keys DO NOT match!")
            
            execution_log['success'] = True
            execution_log['mutual_authentication'] = sk_u == sk_v
            execution_log['session_key'] = sk_u.hex()
            
            logger.info("\n" + "=" * 60)
            logger.info("✓ UMAPE AUTHENTICATION PROTOCOL COMPLETED SUCCESSFULLY")
            logger.info("=" * 60)
            
            return execution_log
            
        except Exception as e:
            logger.error(f"\n✗ Protocol execution failed: {str(e)}")
            execution_log['success'] = False
            execution_log['error'] = str(e)
            return execution_log


def test_protocol_execution():
    """Test complete protocol execution."""
    from umape_core import TrustedAuthority
    
    logger.info("\n\n" + "=" * 60)
    logger.info("UMAPE PROTOCOL TEST")
    logger.info("=" * 60)
    
    # Setup
    ta = TrustedAuthority()
    ta.setup_phase()
    
    # Register RSU
    rsu_id = "RSU_001"
    ta.register_rsu(rsu_id)
    
    # Register UAV
    uav_id = "UAV_001"
    uav_reg = ta.register_uav(uav_id, rsu_id)
    
    # Register Vehicle
    vehicle_id = "VEH_001"
    vehicle_pw = "password123"
    vehicle_reg = ta.register_vehicle(vehicle_id, vehicle_pw)
    
    # Create entity instances
    vehicle = type('Vehicle', (), {
        'vehicle_id': vehicle_id,
        'password': vehicle_pw,
        'c': vehicle_reg['c'],
        'a4': vehicle_reg['a4'],
        'a3': vehicle_reg['a3'],
        'crypto': UMAPECrypto(),
    })()
    
    uav = type('UAV', (), {
        'uav_id': uav_id,
        'a2': uav_reg['a2'],
        'b': uav_reg['b'],
        'a3': uav_reg['a3'],
        'crypto': UMAPECrypto(),
    })()
    
    rsu_data = ta.registered_rsus[rsu_id]
    rsu = type('RSU', (), {
        'rsu_id': rsu_id,
        'a1': rsu_data['a1'],
        'b': rsu_data['b'],
        'crypto': UMAPECrypto(),
    })()
    
    # Execute protocol
    orchestrator = ProtocolOrchestrator()
    result = orchestrator.execute_protocol(vehicle, uav, rsu)
    
    return result


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    result = test_protocol_execution()
    print("\n\nFinal Result:")
    print(f"Success: {result.get('success')}")
    print(f"Mutual Authentication: {result.get('mutual_authentication')}")
    print(f"Session Key: {result.get('session_key')[:32]}...")
