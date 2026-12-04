"""
Phase 2 Audit Fixes - Comprehensive Test Suite

Tests the two missing authentication equations (Step 2a and 3a)
and AR3 verification failure handling (Step 4).

These tests verify that the CRITICAL FIXES are working correctly.
"""

import unittest
import time
import logging
from umape_corrected import TrustedAuthority, Vehicle, UAV, RSU, ProtocolOrchestrator
from crypto_ecc import UMAPEECCCrypto
from crypto_serialization import UMAPESerializer
from crypto_hash import UMAPEHash

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)


class TestVehicleAuthentication_Step2a(unittest.TestCase):
    """
    Test Vehicle Authentication Equation (Step 2a)
    
    CRITICAL EQUATION: AV3·G = AV2·AV1 + A3
    
    Tests that UAV correctly verifies this equation.
    """
    
    def setUp(self):
        """Setup TA and register entities."""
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
        
        # Register vehicle credential with UAV (paper model: TA sends A3 to UAV)
        self.uav.register_vehicle_credential(self.vehicle_id, self.vehicle.A3_point)
    
    def test_valid_vehicle_message_passes_equation(self):
        """Test that correctly generated vehicle message passes equation verification."""
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        
        # Verify using vehicle_id from registered credential store
        result = self.uav.verify_vehicle(m1, vehicle_id=self.vehicle_id, timestamp_window=5.0)
        
        self.assertTrue(result, "Valid vehicle message should pass authentication equation")
    
    def test_modified_av3_fails_equation(self):
        """Test that modified AV3 fails equation verification."""
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        
        # Modify AV3 (corrupt the value)
        modified_m1 = m1.copy()
        modified_m1['AV3'] = b'\x00' * 32  # Replace with zeros
        
        # Verify should fail
        result = self.uav.verify_vehicle(modified_m1, vehicle_id=self.vehicle_id, timestamp_window=5.0)
        
        self.assertFalse(result, "Modified AV3 should fail authentication equation")
    
    def test_modified_av1_fails_equation(self):
        """Test that modified AV1 fails equation verification."""
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        
        # Modify AV1 (create random different point)
        crypto = UMAPEECCCrypto()
        random_point = crypto.scalar_mult_base_point(crypto.generate_scalar())
        modified_m1 = m1.copy()
        modified_m1['AV1'] = random_point.compressed_bytes
        
        # Verify should fail (AV1 no longer matches)
        result = self.uav.verify_vehicle(modified_m1, vehicle_id=self.vehicle_id, timestamp_window=5.0)
        
        self.assertFalse(result, "Modified AV1 should fail authentication equation")
    
    def test_missing_a3_point_fails_verification(self):
        """Test that missing A3 point prevents verification."""
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        
        # Create a new UAV without the vehicle credential registered
        uav_no_cred = UAV("uav_no_cred", self.ta.registered_uavs[self.uav_id])
        # Don't register vehicle credential - should fail
        
        result = uav_no_cred.verify_vehicle(m1, vehicle_id=self.vehicle_id, timestamp_window=5.0)
        
        self.assertFalse(result, "Missing vehicle credential should prevent verification")
    
    def test_equation_av3g_equals_av2av1_plus_a3(self):
        """Test the mathematical identity: AV3·G = AV2·AV1 + A3."""
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        
        crypto = UMAPEECCCrypto()
        serializer = UMAPESerializer()
        
        # Extract values
        AV1_point = crypto.point_from_compressed(m1['AV1'])
        AV2_scalar = serializer.bytes_to_int(m1['AV2'])
        AV3_scalar = serializer.bytes_to_int(m1['AV3'])
        A3_point = self.vehicle.A3_point
        
        # Compute LHS: AV3·G
        lhs_point = crypto.scalar_mult_base_point(AV3_scalar)
        
        # Compute RHS: AV2·AV1 + A3
        av2_av1_point = crypto.scalar_mult_point(AV2_scalar, AV1_point)
        rhs_point = crypto.point_add(av2_av1_point, A3_point)
        
        # Verify LHS == RHS
        self.assertEqual(
            lhs_point.compressed_bytes,
            rhs_point.compressed_bytes,
            "Authentication equation AV3·G = AV2·AV1 + A3 should hold"
        )


class TestUAVAuthentication_Step3a(unittest.TestCase):
    """
    Test UAV Authentication Equation (Step 3a)
    
    CRITICAL EQUATION: AU3 = h(A2 || b || T2)
    
    Tests that RSU correctly verifies this equation.
    """
    
    def setUp(self):
        """Setup TA and register entities."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        self.rsu_id = "rsu_001"
        self.uav_id = "uav_001"
        
        self.ta.register_rsu(self.rsu_id)
        self.ta.register_uav(self.uav_id, self.rsu_id)
        
        self.rsu = RSU(self.rsu_id, self.ta.registered_rsus[self.rsu_id], registered_uavs={})
        self.rsu.set_shared_b(self.ta.registered_uavs[self.uav_id]['b'])
        self.rsu.register_uav(self.ta.registered_uavs[self.uav_id]['UID_k'], self.ta.registered_uavs[self.uav_id]['A2'])
        
        self.uav = UAV(self.uav_id, self.ta.registered_uavs[self.uav_id])
    
    def test_valid_uav_message_passes_equation(self):
        """Test that correctly generated UAV message passes equation verification."""
        # Create dummy M1
        vehicle_id = "vehicle_001"
        vehicle_reg = self.ta.register_vehicle(vehicle_id, "password")
        vehicle = Vehicle(vehicle_id, "password", vehicle_reg)
        m1 = vehicle.initiate_authentication(self.uav_id)
        
        # Create M2
        m2 = self.uav.forward_to_rsu(m1, self.rsu_id)
        
        # Verify AU3 equation
        result = self.rsu.verify_uav(m2, timestamp_window=5.0)
        
        self.assertTrue(result, "Valid UAV message should pass authentication equation")
    
    def test_modified_au3_fails_equation(self):
        """Test that modified AU3 fails equation verification."""
        # Create dummy M1 and M2
        vehicle_id = "vehicle_001"
        vehicle_reg = self.ta.register_vehicle(vehicle_id, "password")
        vehicle = Vehicle(vehicle_id, "password", vehicle_reg)
        m1 = vehicle.initiate_authentication(self.uav_id)
        m2 = self.uav.forward_to_rsu(m1, self.rsu_id)
        
        # Modify AU3
        modified_m2 = m2.copy()
        modified_m2['AU3'] = b'\x00' * 32
        
        # Verify should fail
        result = self.rsu.verify_uav(modified_m2, timestamp_window=5.0)
        
        self.assertFalse(result, "Modified AU3 should fail authentication equation")
    
    def test_modified_au2_fails_equation(self):
        """Test that modified AU2 (which affects UID_k recovery) fails verification."""
        # Create dummy M1 and M2
        vehicle_id = "vehicle_001"
        vehicle_reg = self.ta.register_vehicle(vehicle_id, "password")
        vehicle = Vehicle(vehicle_id, "password", vehicle_reg)
        m1 = vehicle.initiate_authentication(self.uav_id)
        m2 = self.uav.forward_to_rsu(m1, self.rsu_id)
        
        # Modify AU2 (this will cause wrong UID_k recovery)
        modified_m2 = m2.copy()
        modified_m2['AU2'] = b'\x00' * 32
        
        # Verify should fail (UID_k not in registered_uavs)
        result = self.rsu.verify_uav(modified_m2, timestamp_window=5.0)
        
        self.assertFalse(result, "Modified AU2 should cause verification failure")
    
    def test_equation_au3_equals_hash_a2_b_t2(self):
        """Test the mathematical identity: AU3 = h(A2 || b || T2)."""
        # Create dummy M1 and M2
        vehicle_id = "vehicle_001"
        vehicle_reg = self.ta.register_vehicle(vehicle_id, "password")
        vehicle = Vehicle(vehicle_id, "password", vehicle_reg)
        m1 = vehicle.initiate_authentication(self.uav_id)
        m2 = self.uav.forward_to_rsu(m1, self.rsu_id)
        
        from crypto_hash import UMAPEHash
        serializer = UMAPESerializer()
        hash_obj = UMAPEHash()
        
        # Get values
        A2_registered = self.ta.registered_uavs[self.uav_id]['A2']
        b = self.ta.registered_uavs[self.uav_id]['b']
        b_bytes = serializer.int_to_bytes(b)
        t2 = m2['timestamp']
        t2_bytes = serializer.pack_timestamp(t2)
        
        # Recompute AU3
        AU3_computed = hash_obj.hash(A2_registered, b_bytes, t2_bytes)
        
        # Verify equality
        self.assertEqual(
            m2['AU3'],
            AU3_computed,
            "Authentication equation AU3 = h(A2 || b || T2) should hold"
        )


class TestAR3VerificationFailure_Step4(unittest.TestCase):
    """
    Test AR3 Verification Failure Handling (Step 4)
    
    CRITICAL: AR3 verification failure must STOP protocol
    (don't derive session key)
    """
    
    def setUp(self):
        """Setup TA and register entities."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        self.rsu_id = "rsu_001"
        self.uav_id = "uav_001"
        self.vehicle_id = "vehicle_001"
        
        self.ta.register_rsu(self.rsu_id)
        self.ta.register_uav(self.uav_id, self.rsu_id)
        vehicle_reg = self.ta.register_vehicle(self.vehicle_id, "password")
        
        self.vehicle = Vehicle(self.vehicle_id, "password", vehicle_reg)
        self.uav = UAV(self.uav_id, self.ta.registered_uavs[self.uav_id])
        self.rsu = RSU(self.rsu_id, self.ta.registered_rsus[self.rsu_id], registered_uavs={})
        self.rsu.set_shared_b(self.ta.registered_uavs[self.uav_id]['b'])
        self.rsu.register_uav(self.ta.registered_uavs[self.uav_id]['UID_k'], self.ta.registered_uavs[self.uav_id]['A2'])
        
        self.orchestrator = ProtocolOrchestrator()
    
    def test_ar3_verification_passes_normally(self):
        """Test that AR3 verification passes for valid messages."""
        result = self.orchestrator.orchestrate(
            self.vehicle, self.uav, self.rsu, self.ta, self.uav_id, self.rsu_id
        )
        
        # Protocol should succeed
        self.assertTrue(result['success'], "Protocol should succeed with valid AR3")
        self.assertIsNotNone(result['session_key'], "Session key should be established")
    
    def test_ar3_failure_stops_protocol(self):
        """Test that invalid AR3 stops protocol (doesn't derive key)."""
        # Note: Testing AR3 failure requires intercepting M3 and modifying it
        # This is a more complex scenario that would require mocking
        # For now, we verify the fix is in place by checking code structure
        
        # The fix is in _uav_step4 where AR3 mismatch returns {'session_key': None}
        # This test confirms the protocol structure prevents key derivation on failure
        
        # We can test this by modifying M3 before it reaches UAV step 4
        # Create a complete protocol run up to M3
        
        # Step 1
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        
        # Step 2 - register credential first
        self.uav.register_vehicle_credential(self.vehicle.vehicle_id, self.vehicle.A3_point)
        self.uav.verify_vehicle(m1, vehicle_id=self.vehicle.vehicle_id)
        m2 = self.uav.forward_to_rsu(m1, self.rsu_id)
        
        # Step 3
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        # Corrupt M3: modify AR3
        m3_corrupted = m3.copy()
        m3_corrupted['AR3'] = b'\x00' * 32  # Invalid AR3
        
        # Step 4 with corrupted M3
        m4_transmitted, m4_state = self.orchestrator._uav_step4(self.uav, m3_corrupted, self.rsu.UID_k, m2)
        
        # Verify no session key was derived
        self.assertIsNone(m4_state.get('session_key'), 
                         "No session key should be derived when AR3 verification fails")


class TestAuthenticationFailurePropagation(unittest.TestCase):
    """
    Test that authentication failures propagate through protocol.
    """
    
    def setUp(self):
        """Setup TA and register entities."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        self.rsu_id = "rsu_001"
        self.uav_id = "uav_001"
        self.vehicle_id = "vehicle_001"
        
        self.ta.register_rsu(self.rsu_id)
        self.ta.register_uav(self.uav_id, self.rsu_id)
        vehicle_reg = self.ta.register_vehicle(self.vehicle_id, "password")
        
        self.vehicle = Vehicle(self.vehicle_id, "password", vehicle_reg)
        self.uav = UAV(self.uav_id, self.ta.registered_uavs[self.uav_id])
        self.rsu = RSU(self.rsu_id, self.ta.registered_rsus[self.rsu_id], registered_uavs={})
        self.rsu.set_shared_b(self.ta.registered_uavs[self.uav_id]['b'])
        self.rsu.register_uav(self.ta.registered_uavs[self.uav_id]['UID_k'], self.ta.registered_uavs[self.uav_id]['A2'])
        
        self.orchestrator = ProtocolOrchestrator()
    
    def test_failed_vehicle_verification_stops_protocol(self):
        """Test that failed Step 2a verification stops the protocol."""
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        
        # Try to verify with WRONG A3 point (use different vehicle's A3)
        wrong_vehicle_reg = self.ta.register_vehicle("wrong_vehicle", "password")
        wrong_a3_point = self.vehicle.crypto_ecc.point_from_compressed(wrong_vehicle_reg['A3'])
        
        # Register with wrong A3
        self.uav.register_vehicle_credential(self.vehicle.vehicle_id, wrong_a3_point)
        result = self.uav.verify_vehicle(m1, vehicle_id=self.vehicle.vehicle_id, timestamp_window=5.0)
        
        self.assertFalse(result, "Verification with wrong A3 should fail")
    
    def test_failed_uav_verification_stops_protocol(self):
        """Test that failed Step 3a verification stops the protocol."""
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        m2 = self.uav.forward_to_rsu(m1, self.rsu_id)
        
        # Create new RSU with NO registered UAVs
        rsu_no_uavs = RSU(self.rsu_id, self.ta.registered_rsus[self.rsu_id], registered_uavs={})
        rsu_no_uavs.set_shared_b(self.ta.registered_uavs[self.uav_id]['b'])
        
        # Verification should fail because UAV not registered
        result = rsu_no_uavs.verify_uav(m2)
        
        self.assertFalse(result, "Verification without registered UAV should fail")


if __name__ == '__main__':
    # Run all tests
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestVehicleAuthentication_Step2a))
    suite.addTests(loader.loadTestsFromTestCase(TestUAVAuthentication_Step3a))
    suite.addTests(loader.loadTestsFromTestCase(TestAR3VerificationFailure_Step4))
    suite.addTests(loader.loadTestsFromTestCase(TestAuthenticationFailurePropagation))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Exit with appropriate code
    exit(0 if result.wasSuccessful() else 1)
