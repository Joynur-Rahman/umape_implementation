"""
Step 5 Vehicle Final Processing - Focused Unit Tests

Tests the Vehicle's final authentication step:
- Vehicle receives M4 from UAV (via RSU)
- Vehicle verifies AR3 equation (Step 4 correctness)
- Vehicle verifies AU4 confirmation (Session key agreement)
- Vehicle derives session key SK_V

These tests ensure Vehicle properly validates UAV's response
and correctly derives the session key.
"""

import unittest
import time
import logging
from umape_corrected import (
    TrustedAuthority, Vehicle, UAV, RSU, ProtocolOrchestrator
)
from crypto_ecc import UMAPEECCCrypto
from crypto_serialization import UMAPESerializer
from crypto_hash import UMAPEHash

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)


class TestStep5VehicleValidM4(unittest.TestCase):
    """Test Vehicle accepts valid M4 message and completes authentication."""
    
    def setUp(self):
        """Setup complete protocol infrastructure."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        self.rsu_id = "rsu_001"
        self.uav_id = "uav_001"
        self.vehicle_id = "vehicle_001"
        
        self.ta.register_rsu(self.rsu_id)
        self.ta.register_uav(self.uav_id, self.rsu_id)
        self.vehicle_reg = self.ta.register_vehicle(self.vehicle_id, "password")
        
        self.vehicle = Vehicle(self.vehicle_id, "password", self.vehicle_reg)
        self.uav = UAV(self.uav_id, self.ta.registered_uavs[self.uav_id])
        self.rsu = RSU(self.rsu_id, self.ta.registered_rsus[self.rsu_id])
        self.rsu.set_shared_b(self.ta.registered_uavs[self.uav_id]['b'])
        self.rsu.register_uav(
            self.ta.registered_uavs[self.uav_id]['UID_k'],
            self.ta.registered_uavs[self.uav_id]['A2']
        )
        
        # Use TA distribution flow (paper-compliant model) instead of direct injection
        self.ta.distribute_vehicle_credential_to_uav(self.uav_id, self.vehicle_id)
        
        self.orchestrator = ProtocolOrchestrator()
    
    def test_valid_m4_accepted(self):
        """Test that Vehicle accepts valid M4 message and completes authentication."""
        # Run complete protocol
        result = self.orchestrator.orchestrate(
            self.vehicle, self.uav, self.rsu, self.ta,
            self.uav_id, self.rsu_id
        )
        
        # Protocol should complete successfully
        self.assertTrue(result['success'], "Protocol should complete successfully")
        self.assertIsNotNone(result['vehicle_key'], "Vehicle should derive session key")
        self.assertIsNotNone(result['uav_key'], "UAV should derive session key")
        self.assertEqual(len(result['errors']), 0, "No errors should occur")
    
    def test_session_keys_match(self):
        """Test that Vehicle's SK_V matches UAV's SK_U."""
        result = self.orchestrator.orchestrate(
            self.vehicle, self.uav, self.rsu, self.ta,
            self.uav_id, self.rsu_id
        )
        
        self.assertTrue(result['success'], "Protocol should complete")
        self.assertTrue(result['session_key_match'], "Session keys should match")
        self.assertEqual(result['vehicle_key'], result['uav_key'], 
                        "Vehicle and UAV derived keys should be identical")
    
    def test_vehicle_derives_session_key_with_correct_format(self):
        """Test that Vehicle derives session key with correct format (256 bits)."""
        result = self.orchestrator.orchestrate(
            self.vehicle, self.uav, self.rsu, self.ta,
            self.uav_id, self.rsu_id
        )
        
        # Session key should be 256 bits (64 hex characters or 32 bytes)
        self.assertTrue(result['success'], "Protocol should complete")
        vehicle_key_hex = result['vehicle_key']
        
        self.assertIsNotNone(vehicle_key_hex, "Vehicle key should exist")
        self.assertEqual(len(vehicle_key_hex), 64, 
                        "Vehicle key should be 256 bits (64 hex chars)")


class TestStep5VehicleMessageFlow(unittest.TestCase):
    """Test Vehicle correctly processes messages through Steps 1-5."""
    
    def setUp(self):
        """Setup protocol."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        self.rsu_id = "rsu_001"
        self.uav_id = "uav_001"
        self.vehicle_id = "vehicle_001"
        
        self.ta.register_rsu(self.rsu_id)
        self.ta.register_uav(self.uav_id, self.rsu_id)
        self.vehicle_reg = self.ta.register_vehicle(self.vehicle_id, "password")
        
        self.vehicle = Vehicle(self.vehicle_id, "password", self.vehicle_reg)
        self.uav = UAV(self.uav_id, self.ta.registered_uavs[self.uav_id])
        self.rsu = RSU(self.rsu_id, self.ta.registered_rsus[self.rsu_id])
        self.rsu.set_shared_b(self.ta.registered_uavs[self.uav_id]['b'])
        self.rsu.register_uav(
            self.ta.registered_uavs[self.uav_id]['UID_k'],
            self.ta.registered_uavs[self.uav_id]['A2']
        )
        
        # Use TA distribution flow (paper-compliant model) instead of direct injection
        self.ta.distribute_vehicle_credential_to_uav(self.uav_id, self.vehicle_id)
        
        self.crypto = UMAPEECCCrypto()
        self.serializer = UMAPESerializer()
    
    def test_message_flow_steps_1_to_3(self):
        """Test that Vehicle correctly initiates and messages flow through Steps 1-3."""
        # Sync TA-distributed credentials to UAV instance (mimics orchestrator.orchestrate)
        if self.uav_id in self.ta.registered_uavs:
            ta_uav_data = self.ta.registered_uavs[self.uav_id]
            if '_distributed_vehicle_credentials' in ta_uav_data:
                self.uav._distributed_vehicle_credentials = ta_uav_data['_distributed_vehicle_credentials']
        
        # Step 1: Vehicle initiates
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        
        self.assertIn('AV1', m1, "M1 should contain AV1")
        self.assertIn('AV2', m1, "M1 should contain AV2")
        self.assertIn('AV3', m1, "M1 should contain AV3")
        self.assertIn('timestamp', m1, "M1 should contain timestamp")
        
        # Step 2a: UAV verifies vehicle using TA-distributed credential (no direct injection)
        verify_result = self.uav.verify_vehicle(m1, vehicle_id=self.vehicle.vehicle_id)
        self.assertTrue(verify_result, "UAV should verify Vehicle using TA-distributed credential")
        
        # Step 2b: UAV forwards to RSU
        m2 = self.uav.forward_to_rsu(m1, self.rsu_id)
        
        self.assertIn('AU1', m2, "M2 should contain AU1")
        self.assertIn('AU2', m2, "M2 should contain AU2")
        self.assertIn('AU3', m2, "M2 should contain AU3")
        
        # Step 3a: RSU verifies UAV
        verify_result = self.rsu.verify_uav(m2)
        self.assertTrue(verify_result, "RSU should verify UAV message")
        
        # Step 3b: RSU forwards challenge to UAV
        m3 = self.rsu.forward_to_uav(m2)
        
        self.assertIn('AR1', m3, "M3 should contain AR1")
        self.assertIn('AR3', m3, "M3 should contain AR3")
        self.assertIn('AR4', m3, "M3 should contain AR4")
        self.assertIn('timestamp', m3, "M3 should contain timestamp")
    
    def test_ar3_verification_in_step_4(self):
        """Test that UAV Step 4 correctly verifies AR3 equation with TA-distributed credential."""
        # Sync TA-distributed credentials to UAV instance
        if self.uav_id in self.ta.registered_uavs:
            ta_uav_data = self.ta.registered_uavs[self.uav_id]
            if '_distributed_vehicle_credentials' in ta_uav_data:
                self.uav._distributed_vehicle_credentials = ta_uav_data['_distributed_vehicle_credentials']
        
        # Run Steps 1-3 using TA-distributed credential (no direct injection)
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        self.uav.verify_vehicle(m1, vehicle_id=self.vehicle.vehicle_id)
        m2 = self.uav.forward_to_rsu(m1, self.rsu_id)
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        # Verify AR3 equation: AR3 = h(UID_k || a3*AU1 || T3)
        # We can verify this by recomputing it
        AR1_point = self.uav.crypto_ecc.point_from_compressed(m3['AR1'])
        AR2_point = self.uav.crypto_ecc.scalar_mult_point(self.uav.a2, AR1_point)
        AR2_bytes = AR2_point.compressed_bytes
        
        timestamp_bytes = self.uav.serializer.pack_timestamp(m3['timestamp'])
        AR3_expected = self.uav.crypto_hash.hash(self.rsu.UID_k, AR2_bytes, timestamp_bytes)
        
        # The AR3 in M3 should match the computed value
        self.assertEqual(m3['AR3'], AR3_expected,
                        "AR3 equation verified: AR3 = h(UID_k || a2*AR1 || T3)")


class TestStep5VehicleRejectionScenarios(unittest.TestCase):
    """Test Vehicle/UAV rejection of invalid messages in Step 5 path."""
    
    def setUp(self):
        """Setup protocol."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        self.rsu_id = "rsu_001"
        self.uav_id = "uav_001"
        self.vehicle_id = "vehicle_001"
        
        self.ta.register_rsu(self.rsu_id)
        self.ta.register_uav(self.uav_id, self.rsu_id)
        self.vehicle_reg = self.ta.register_vehicle(self.vehicle_id, "password")
        
        self.vehicle = Vehicle(self.vehicle_id, "password", self.vehicle_reg)
        self.uav = UAV(self.uav_id, self.ta.registered_uavs[self.uav_id])
        self.rsu = RSU(self.rsu_id, self.ta.registered_rsus[self.rsu_id])
        self.rsu.set_shared_b(self.ta.registered_uavs[self.uav_id]['b'])
        self.rsu.register_uav(
            self.ta.registered_uavs[self.uav_id]['UID_k'],
            self.ta.registered_uavs[self.uav_id]['A2']
        )
        
        # Use TA distribution flow (paper-compliant model) instead of direct injection
        self.ta.distribute_vehicle_credential_to_uav(self.uav_id, self.vehicle_id)
        
        self.crypto = UMAPEECCCrypto()
        self.serializer = UMAPESerializer()
        self.hash = UMAPEHash()
    
    def test_ar1_tampering_detected_in_ar3_verification(self):
        """Test that modified AR1 causes AR3 verification failure through _uav_step4()."""
        # Setup fresh protocol instances with TA distribution
        vehicle_tamper = Vehicle(self.vehicle_id, "password", self.vehicle_reg)
        uav_tamper = UAV(self.uav_id, self.ta.registered_uavs[self.uav_id])
        rsu_tamper = RSU(self.rsu_id, self.ta.registered_rsus[self.rsu_id])
        rsu_tamper.set_shared_b(self.ta.registered_uavs[self.uav_id]['b'])
        rsu_tamper.register_uav(
            self.ta.registered_uavs[self.uav_id]['UID_k'],
            self.ta.registered_uavs[self.uav_id]['A2']
        )
        
        # Distribute credential via TA (paper-compliant)
        self.ta.distribute_vehicle_credential_to_uav(self.uav_id, self.vehicle_id)
        
        # Sync to UAV instance
        if self.uav_id in self.ta.registered_uavs:
            ta_uav_data = self.ta.registered_uavs[self.uav_id]
            if '_distributed_vehicle_credentials' in ta_uav_data:
                uav_tamper._distributed_vehicle_credentials = ta_uav_data['_distributed_vehicle_credentials']
        
        # Steps 1-3: Get to M3 using TA-distributed credential (no direct injection)
        m1 = vehicle_tamper.initiate_authentication(self.uav_id)
        uav_tamper.verify_vehicle(m1, vehicle_id=vehicle_tamper.vehicle_id)
        m2 = uav_tamper.forward_to_rsu(m1, self.rsu_id)
        rsu_tamper.verify_uav(m2)
        m3_legit = rsu_tamper.forward_to_uav(m2)
        
        # POSITIVE CONTROL: Verify _uav_step4() succeeds with valid M3
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(uav_tamper, m3_legit, rsu_tamper.UID_k, m2)
        self.assertIsNotNone(m4_state.get('session_key'),
                            "_uav_step4() should succeed with valid M3 (positive control)")
        
        # Create tampered M3 by replacing AR1
        m3_tampered = m3_legit.copy()
        random_ar1 = self.crypto.scalar_mult_base_point(self.crypto.generate_scalar())
        m3_tampered['AR1'] = random_ar1.compressed_bytes
        
        # ACTUAL IMPLEMENTATION TEST: Call _uav_step4() with tampered M3
        m4_transmitted_tampered, m4_state_tampered = orchestrator._uav_step4(uav_tamper, m3_tampered, rsu_tamper.UID_k, m2)
        
        # With tampered AR1, _uav_step4() should return session_key: None (rejection)
        self.assertIsNone(m4_state_tampered.get('session_key'),
                         "_uav_step4() must reject tampered M3 and return session_key=None")
    
    def test_stale_timestamp_in_m3_causes_rejection(self):
        """Test that stale timestamp in M3 is rejected by _uav_step4()."""
        # Create fresh instances with TA distribution
        vehicle_stale = Vehicle(self.vehicle_id, "password", self.vehicle_reg)
        uav_stale = UAV(self.uav_id, self.ta.registered_uavs[self.uav_id])
        rsu_stale = RSU(self.rsu_id, self.ta.registered_rsus[self.rsu_id])
        rsu_stale.set_shared_b(self.ta.registered_uavs[self.uav_id]['b'])
        rsu_stale.register_uav(
            self.ta.registered_uavs[self.uav_id]['UID_k'],
            self.ta.registered_uavs[self.uav_id]['A2']
        )
        
        # Distribute credential via TA (paper-compliant)
        self.ta.distribute_vehicle_credential_to_uav(self.uav_id, self.vehicle_id)
        
        # Sync to UAV instance
        if self.uav_id in self.ta.registered_uavs:
            ta_uav_data = self.ta.registered_uavs[self.uav_id]
            if '_distributed_vehicle_credentials' in ta_uav_data:
                uav_stale._distributed_vehicle_credentials = ta_uav_data['_distributed_vehicle_credentials']
        
        # Steps 1-3: Get to M3 using TA-distributed credential (no direct injection)
        m1 = vehicle_stale.initiate_authentication(self.uav_id)
        uav_stale.verify_vehicle(m1, vehicle_id=vehicle_stale.vehicle_id)
        m2 = uav_stale.forward_to_rsu(m1, self.rsu_id)
        rsu_stale.verify_uav(m2)
        m3_legit = rsu_stale.forward_to_uav(m2)
        
        # POSITIVE CONTROL: Verify _uav_step4() succeeds with valid M3
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(uav_stale, m3_legit, rsu_stale.UID_k, m2)
        self.assertIsNotNone(m4_state.get('session_key'),
                            "_uav_step4() should succeed with valid M3 (positive control)")
        
        # Create M3 with stale timestamp (60 seconds old - well outside 5-second window)
        m3_stale = m3_legit.copy()
        m3_stale['timestamp'] = time.time() - 60.0
        
        # NEGATIVE TEST: Call _uav_step4() with stale M3
        m4_transmitted_stale, m4_state_stale = orchestrator._uav_step4(uav_stale, m3_stale, rsu_stale.UID_k, m2)
        
        # With stale timestamp, _uav_step4() MUST reject and return session_key: None
        self.assertIsNone(m4_state_stale.get('session_key'),
                         "Stale M3 must be rejected - session_key must be None")
        
        # POSITIVE CONTROL: Verify _uav_step4() succeeds with valid M3
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(uav_stale, m3_legit, rsu_stale.UID_k, m2)
        self.assertIsNotNone(m4_state.get('session_key'),
                            "_uav_step4() should succeed with valid M3 (positive control)")
        
        # Create M3 with stale timestamp (60 seconds old - well outside 5-second window)
        m3_stale = m3_legit.copy()
        m3_stale['timestamp'] = time.time() - 60.0
        
        # NEGATIVE TEST: Call _uav_step4() with stale M3
        m4_transmitted_stale, m4_state_stale = orchestrator._uav_step4(uav_stale, m3_stale, rsu_stale.UID_k, m2)
        
        # With stale timestamp, _uav_step4() MUST reject and return session_key: None
        self.assertIsNone(m4_state_stale.get('session_key'),
                         "Stale M3 must be rejected - session_key must be None")


class TestStep5VehicleMessageFormats(unittest.TestCase):
    """Test M4 message format and vehicle's session key derivation."""
    
    def setUp(self):
        """Setup protocol."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        self.rsu_id = "rsu_001"
        self.uav_id = "uav_001"
        self.vehicle_id = "vehicle_001"
        
        self.ta.register_rsu(self.rsu_id)
        self.ta.register_uav(self.uav_id, self.rsu_id)
        self.vehicle_reg = self.ta.register_vehicle(self.vehicle_id, "password")
        
        self.vehicle = Vehicle(self.vehicle_id, "password", self.vehicle_reg)
        self.uav = UAV(self.uav_id, self.ta.registered_uavs[self.uav_id])
        self.rsu = RSU(self.rsu_id, self.ta.registered_rsus[self.rsu_id])
        self.rsu.set_shared_b(self.ta.registered_uavs[self.uav_id]['b'])
        self.rsu.register_uav(
            self.ta.registered_uavs[self.uav_id]['UID_k'],
            self.ta.registered_uavs[self.uav_id]['A2']
        )
        
        self.orchestrator = ProtocolOrchestrator()
    
    def test_m4_session_key_is_256_bits(self):
        """Test that M4-derived session key has correct size (256 bits = 32 bytes)."""
        result = self.orchestrator.orchestrate(
            self.vehicle, self.uav, self.rsu, self.ta,
            self.uav_id, self.rsu_id
        )
        
        self.assertTrue(result['success'], "Protocol should complete")
        
        # Session key should be 256 bits (64 hex characters)
        vehicle_key = result['vehicle_key']
        self.assertEqual(len(vehicle_key), 64, 
                        "Session key should be 256 bits (64 hex chars)")
        
        # Session key should be valid hex
        try:
            bytes.fromhex(vehicle_key)
        except ValueError:
            self.fail("Session key should be valid hexadecimal")
    
    def test_vehicle_key_derivation_independent_runs(self):
        """Test that Vehicle's session key derivation is consistent with UAV's.
        
        Each independent protocol run generates different session keys (due to random
        values a1, a2, a3), which is correct. This test verifies that for the SAME
        protocol run, Vehicle and UAV always agree on the session key.
        """
        # Run protocol once
        result1 = self.orchestrator.orchestrate(
            self.vehicle, self.uav, self.rsu, self.ta,
            self.uav_id, self.rsu_id
        )
        
        # Protocol should succeed
        self.assertTrue(result1['success'], "First run should succeed")
        
        # Vehicle and UAV should derive the same key in this run
        self.assertIsNotNone(result1['vehicle_key'], "Vehicle should derive key")
        self.assertIsNotNone(result1['uav_key'], "UAV should derive key")
        self.assertEqual(result1['vehicle_key'], result1['uav_key'],
                        "Vehicle and UAV must agree on session key")


if __name__ == '__main__':
    unittest.main()
