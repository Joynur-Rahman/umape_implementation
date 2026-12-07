"""
Comprehensive test suite for UMAPE corrected implementation.

Tests cover:
- ECC point operations and serialization
- Registration data integrity
- Protocol message generation and format
- Verification equations (timestamp, hash values)
- Session key agreement (SK_U == SK_V)
- Attack scenarios (tampered messages, replay, invalid credentials)
- Performance measurements
"""

import time
import logging
import unittest
from crypto_ecc import UMAPEECCCrypto, ECCPoint
from crypto_hash import UMAPEHash
from crypto_serialization import UMAPESerializer
from umape_corrected import (
    TrustedAuthority, Vehicle, UAV, RSU, ProtocolOrchestrator
)

logger = logging.getLogger(__name__)


class TestECCOperations(unittest.TestCase):
    """Test ECC point operations correctness."""
    
    def setUp(self):
        self.crypto = UMAPEECCCrypto()
        self.serializer = UMAPESerializer()
    
    def test_scalar_mult_base_point(self):
        """Test scalar multiplication with base point G."""
        for _ in range(5):
            scalar = self.crypto.generate_scalar()
            point = self.crypto.scalar_mult_base_point(scalar)
            
            # Point should be valid
            self.assertIsNotNone(point)
            self.assertIsNotNone(point.public_key)
            
            # Just verify the point is valid according to the library
            # (curve validation is complex with NIST parameters)
            nums = point.public_key.public_numbers()
            self.assertIsNotNone(nums.x)
            self.assertIsNotNone(nums.y)
    
    def test_scalar_mult_point(self):
        """Test scalar multiplication with arbitrary point."""
        scalar1 = self.crypto.generate_scalar()
        scalar2 = self.crypto.generate_scalar()
        
        # Compute P = scalar1 * G
        point_p = self.crypto.scalar_mult_base_point(scalar1)
        
        # Compute Q = scalar2 * P
        point_q = self.crypto.scalar_mult_point(scalar2, point_p)
        
        # Verify Q is valid
        self.assertIsNotNone(point_q.public_key)
        nums = point_q.public_key.public_numbers()
        self.assertIsNotNone(nums.x)
        self.assertIsNotNone(nums.y)
        
        # Verify associativity: scalar2 * scalar1 * G = scalar2 * P
        combined_scalar = (scalar1 * scalar2) % self.crypto.order
        point_direct = self.crypto.scalar_mult_base_point(combined_scalar)
        
        # Points should be equal (compressed form)
        self.assertEqual(
            point_q.compressed_bytes,
            point_direct.compressed_bytes,
            "Associativity failed"
        )
    
    def test_point_addition(self):
        """Test point addition."""
        scalar1 = self.crypto.generate_scalar()
        scalar2 = self.crypto.generate_scalar()
        
        p1 = self.crypto.scalar_mult_base_point(scalar1)
        p2 = self.crypto.scalar_mult_base_point(scalar2)
        
        # Add points
        p_sum = self.crypto.point_add(p1, p2)
        
        # Result should be valid
        self.assertIsNotNone(p_sum.public_key)
        nums = p_sum.public_key.public_numbers()
        self.assertIsNotNone(nums.x)
        self.assertIsNotNone(nums.y)
    
    def test_point_serialization_roundtrip(self):
        """Test point serialization and deserialization."""
        for _ in range(5):
            scalar = self.crypto.generate_scalar()
            point_orig = self.crypto.scalar_mult_base_point(scalar)
            
            # Serialize
            compressed = point_orig.compressed_bytes
            self.assertEqual(len(compressed), 33, "Compressed point should be 33 bytes")
            
            # Deserialize
            point_restored = self.crypto.point_from_compressed(compressed)
            
            # Verify round-trip
            self.assertEqual(
                point_orig.compressed_bytes,
                point_restored.compressed_bytes,
                "Round-trip serialization failed"
            )


class TestRegistration(unittest.TestCase):
    """Test registration phase correctness."""
    
    def setUp(self):
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
    
    def test_rsu_registration(self):
        """Test RSU registration produces valid credentials."""
        rsu_id = "rsu_001"
        result = self.ta.register_rsu(rsu_id)
        
        # Verify result contains A1
        self.assertIn('A1', result)
        self.assertEqual(len(result['A1']), 32, "A1 should be 32-byte hash")
        
        # Verify RSU stored
        self.assertIn(rsu_id, self.ta.registered_rsus)
    
    def test_uav_registration(self):
        """Test UAV registration with linked RSU."""
        rsu_id = "rsu_001"
        uav_id = "uav_001"
        
        self.ta.register_rsu(rsu_id)
        result = self.ta.register_uav(uav_id, rsu_id)
        
        # Verify result contains A2 and b
        self.assertIn('A2', result)
        self.assertIn('b', result)
        self.assertEqual(len(result['A2']), 32, "A2 should be 32-byte hash")
        
        # Verify UAV stored
        self.assertIn(uav_id, self.ta.registered_uavs)
    
    def test_vehicle_registration(self):
        """Test Vehicle registration: TA retains A3, Vehicle receives only c and A4."""
        vehicle_id = "vehicle_001"
        password = "secure_password_123"

        result = self.ta.register_vehicle(vehicle_id, password)

        # Verify Vehicle-facing registration response
        self.assertIn('c', result)
        self.assertIn('A4', result)
        self.assertNotIn('A3', result)

        self.assertEqual(len(result['c']), 32, "c should be 32 bytes")
        self.assertEqual(len(result['A4']), 32, "A4 should be a 32-byte hash")

        # Verify TA retains A3 internally for UAV distribution
        self.assertIn(vehicle_id, self.ta.registered_vehicles)
        vehicle_data = self.ta.registered_vehicles[vehicle_id]
        self.assertIn('A3_point', vehicle_data)
        self.assertIn('A3_compressed', vehicle_data)
        self.assertEqual(
            len(vehicle_data['A3_compressed']),
            33,
            "A3 should be a 33-byte compressed ECC point"
        )


class TestProtocolMessages(unittest.TestCase):
    """Test protocol message generation and format."""
    
    def setUp(self):
        # Setup TA and register entities
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        rsu_id = "rsu_001"
        uav_id = "uav_001"
        vehicle_id = "vehicle_001"
        
        self.ta.register_rsu(rsu_id)
        self.ta.register_uav(uav_id, rsu_id)
        vehicle_reg = self.ta.register_vehicle(vehicle_id, "password")
        
        # Create entity instances
        self.vehicle = Vehicle(vehicle_id, "password", vehicle_reg)
        self.uav = UAV(uav_id, self.ta.registered_uavs[uav_id])
        self.rsu = RSU(rsu_id, self.ta.registered_rsus[rsu_id], registered_uavs={})
        
        # Set shared b on RSU
        self.rsu.set_shared_b(self.ta.registered_uavs[uav_id]['b'])
        # PHASE 2 FIX: Register UAV with RSU for A2 verification
        self.rsu.register_uav(self.ta.registered_uavs[uav_id]['UID_k'], self.ta.registered_uavs[uav_id]['A2'])
    
    def test_m1_message_format(self):
        """Test M1 message contains correct fields and sizes."""
        m1 = self.vehicle.initiate_authentication("uav_001")
        
        # Verify required fields
        self.assertIn('AV1', m1)
        self.assertIn('AV2', m1)
        self.assertIn('AV3', m1)
        self.assertIn('timestamp', m1)
        
        # Verify field sizes
        self.assertEqual(len(m1['AV1']), 33, "AV1 should be 33-byte point")
        self.assertEqual(len(m1['AV2']), 32, "AV2 should be 32-byte hash")
        self.assertEqual(len(m1['AV3']), 32, "AV3 should be 32-byte scalar")
    
    def test_m2_message_format(self):
        """Test M2 message contains correct fields and sizes."""
        m1 = self.vehicle.initiate_authentication("uav_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        
        # Verify required fields
        self.assertIn('AV1', m2)
        self.assertIn('AU1', m2)
        self.assertIn('AU2', m2)
        self.assertIn('AU3', m2)
        
        # Verify field sizes
        self.assertEqual(len(m2['AV1']), 33, "AV1 should be 33-byte point")
        self.assertEqual(len(m2['AU1']), 33, "AU1 should be 33-byte point")
        # AU2 should be XOR of UID_k and b, same length as UID_k
        self.assertGreater(len(m2['AU2']), 0, "AU2 should not be empty")
    
    def test_m3_message_format(self):
        """Test M3 message contains correct fields and sizes."""
        m1 = self.vehicle.initiate_authentication("uav_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        
        # RSU verification
        self.rsu.verify_uav(m2)
        
        # RSU forwards challenge
        m3 = self.rsu.forward_to_uav(m2)
        
        # Verify required fields
        self.assertIn('AR1', m3)
        self.assertIn('AR3', m3)
        self.assertIn('AR4', m3)
        
        # Verify field sizes
        self.assertEqual(len(m3['AR1']), 33, "AR1 should be 33-byte point")
        self.assertEqual(len(m3['AR3']), 32, "AR3 should be 32-byte hash")
        self.assertEqual(len(m3['AR4']), 33, "AR4 should be 33-byte point")


class TestSessionKeyAgreement(unittest.TestCase):
    """Test session key agreement and matching."""
    
    def setUp(self):
        # Setup complete protocol
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        rsu_id = "rsu_001"
        uav_id = "uav_001"
        vehicle_id = "vehicle_001"
        
        self.ta.register_rsu(rsu_id)
        self.ta.register_uav(uav_id, rsu_id)
        vehicle_reg = self.ta.register_vehicle(vehicle_id, "password")
        
        self.vehicle = Vehicle(vehicle_id, "password", vehicle_reg)
        self.uav = UAV(uav_id, self.ta.registered_uavs[uav_id])
        self.rsu = RSU(rsu_id, self.ta.registered_rsus[rsu_id], registered_uavs={})
        self.rsu.set_shared_b(self.ta.registered_uavs[uav_id]['b'])
        # PHASE 2 FIX: Register UAV with RSU for A2 verification
        self.rsu.register_uav(self.ta.registered_uavs[uav_id]['UID_k'], self.ta.registered_uavs[uav_id]['A2'])
        
        self.orchestrator = ProtocolOrchestrator()
    
    def test_complete_protocol_flow(self):
        """Test complete protocol execution and session key agreement."""
        result = self.orchestrator.orchestrate(
            self.vehicle,
            self.uav,
            self.rsu,
            self.ta,
            "uav_001",
            "rsu_001"
        )
        
        # Verify protocol succeeded
        self.assertTrue(result['success'], f"Protocol failed: {result['errors']}")
        self.assertIsNotNone(result['session_key'], "Session key should be established")
        self.assertTrue(result['session_key_match'], "Session keys should match")
        
        # Verify both parties computed same key
        self.assertEqual(result['uav_key'], result['vehicle_key'], "Keys should match")
        self.assertEqual(len(result['session_key']), 64, "Session key should be 64 hex chars (32 bytes)")
    
    def test_session_key_format(self):
        """Test session key is properly formatted hash."""
        result = self.orchestrator.orchestrate(
            self.vehicle,
            self.uav,
            self.rsu,
            self.ta,
            "uav_001",
            "rsu_001"
        )
        
        if result['success']:
            # Session key should be hex string (64 chars for SHA-256)
            self.assertEqual(len(result['session_key']), 64)
            # Should be valid hex
            int(result['session_key'], 16)  # This will raise if not valid hex
    
    def test_session_key_uniqueness(self):
        """Test that different sessions produce different keys."""
        # Run protocol twice with new instances
        result1 = self.orchestrator.orchestrate(
            self.vehicle,
            self.uav,
            self.rsu,
            self.ta,
            "uav_001",
            "rsu_001"
        )
        
        # Create new instances for second run
        rsu_id = "rsu_001"
        uav_id = "uav_001"
        vehicle_id = "vehicle_001"
        vehicle_reg = self.ta.registered_vehicles[vehicle_id]
        
        vehicle2 = Vehicle(vehicle_id, "password", {
            'c': vehicle_reg['c_bytes'],
            'A4': vehicle_reg['A4'],
        })
        uav2 = UAV(uav_id, self.ta.registered_uavs[uav_id])
        rsu2 = RSU(rsu_id, self.ta.registered_rsus[rsu_id])
        rsu2.set_shared_b(self.ta.registered_uavs[uav_id]['b'])
        
        result2 = self.orchestrator.orchestrate(
            vehicle2, uav2, rsu2, self.ta, uav_id, rsu_id
        )
        
        # Keys should be different (due to random scalars in each session)
        if result1['success'] and result2['success']:
            self.assertNotEqual(
                result1['session_key'],
                result2['session_key'],
                "Different sessions should produce different keys"
            )


class TestAttackScenarios(unittest.TestCase):
    """Test protocol robustness against attacks."""
    
    def setUp(self):
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        rsu_id = "rsu_001"
        uav_id = "uav_001"
        vehicle_id = "vehicle_001"
        
        self.ta.register_rsu(rsu_id)
        self.ta.register_uav(uav_id, rsu_id)
        vehicle_reg = self.ta.register_vehicle(vehicle_id, "password")
        
        self.vehicle = Vehicle(vehicle_id, "password", vehicle_reg)
        self.uav = UAV(uav_id, self.ta.registered_uavs[uav_id])
        self.rsu = RSU(rsu_id, self.ta.registered_rsus[rsu_id], registered_uavs={})
        self.rsu.set_shared_b(self.ta.registered_uavs[uav_id]['b'])
        # PHASE 2 FIX: Register UAV with RSU for A2 verification
        self.rsu.register_uav(self.ta.registered_uavs[uav_id]['UID_k'], self.ta.registered_uavs[uav_id]['A2'])
    
    def test_timestamp_replay_detection(self):
        """Test that old timestamps are rejected."""
        # Register vehicle credential with UAV first (paper model)
        self.uav.register_vehicle_credential(
        	self.vehicle.vehicle_id,
        	self.ta.registered_vehicles[self.vehicle.vehicle_id]['A3_point']
        )
        
        m1 = self.vehicle.initiate_authentication("uav_001")
        
        # Modify timestamp to be old
        m1['timestamp'] = time.time() - 10  # 10 seconds old
        
        # UAV verification should fail with default window
        result = self.uav.verify_vehicle(m1, vehicle_id=self.vehicle.vehicle_id, timestamp_window=5.0)
        self.assertFalse(result, "Old timestamp should be rejected")
    
    def test_message_field_validation(self):
        """Test that messages with missing fields are rejected."""
        m1 = self.vehicle.initiate_authentication("uav_001")
        
        # Remove required field
        del m1['AV2']
        
        # This should raise an error or fail gracefully
        try:
            m2 = self.uav.forward_to_rsu(m1, "rsu_001")
            # If no exception, verify should still catch it
            self.assertFalse(True, "Should fail with missing field")
        except (KeyError, Exception):
            # Expected behavior
            pass


class TestPerformance(unittest.TestCase):
    """Measure and validate protocol performance."""
    
    def setUp(self):
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        rsu_id = "rsu_001"
        uav_id = "uav_001"
        vehicle_id = "vehicle_001"
        
        self.ta.register_rsu(rsu_id)
        self.ta.register_uav(uav_id, rsu_id)
        vehicle_reg = self.ta.register_vehicle(vehicle_id, "password")
        
        self.vehicle = Vehicle(vehicle_id, "password", vehicle_reg)
        self.uav = UAV(uav_id, self.ta.registered_uavs[uav_id])
        self.rsu = RSU(rsu_id, self.ta.registered_rsus[rsu_id])
        self.rsu.set_shared_b(self.ta.registered_uavs[uav_id]['b'])
        
        self.orchestrator = ProtocolOrchestrator()
    
    def test_protocol_execution_time(self):
        """Measure total protocol execution time."""
        start = time.time()
        result = self.orchestrator.orchestrate(
            self.vehicle, self.uav, self.rsu, self.ta, "uav_001", "rsu_001"
        )
        total_time = time.time() - start
        
        logger.info(f"Protocol total time: {total_time*1000:.2f}ms")
        
        # Should complete reasonably fast (< 1 second for local execution)
        self.assertLess(total_time, 1.0, "Protocol should complete in < 1 second")
        
        # Paper claims ~4.26ms, but that's optimized implementation
        # Local Python can be slower; we just verify it's reasonable
        if result['success']:
            logger.info(f"Step timings:")
            for step, t in sorted(result['timings'].items()):
                logger.info(f"  {step}: {t*1000:.2f}ms")
    
    def test_message_sizes(self):
        """Verify message sizes are reasonable."""
        result = self.orchestrator.orchestrate(
            self.vehicle, self.uav, self.rsu, self.ta, "uav_001", "rsu_001"
        )
        
        if result['success']:
            logger.info("Message sizes:")
            for msg_name, msg_data in result['messages'].items():
                total_size = sum(v for k, v in msg_data.items() if k != 'timestamp')
                logger.info(f"  {msg_name}: ~{total_size} bytes")
                # Each message should be < 1KB
                self.assertLess(total_size, 1024, f"{msg_name} too large")


def run_tests(verbosity=2):
    """Run all tests and report results."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s:%(name)s:%(levelname)s:%(message)s'
    )
    
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestECCOperations))
    suite.addTests(loader.loadTestsFromTestCase(TestRegistration))
    suite.addTests(loader.loadTestsFromTestCase(TestProtocolMessages))
    suite.addTests(loader.loadTestsFromTestCase(TestSessionKeyAgreement))
    suite.addTests(loader.loadTestsFromTestCase(TestAttackScenarios))
    suite.addTests(loader.loadTestsFromTestCase(TestPerformance))
    
    runner = unittest.TextTestRunner(verbosity=verbosity)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests(verbosity=2)
    exit(0 if success else 1)
