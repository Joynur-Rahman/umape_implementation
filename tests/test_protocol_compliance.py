"""
Compliance tests for paper-to-code protocol fidelity.

Tests the distributed protocol model, message formats, and rejection paths.
Verifies that the implementation follows the UMAPE paper specification.

From UMAPE paper: "A UAV-Assisted Secure Mutual Authentication Protocol 
Using Edge-Computing for Enhanced IoV Systems"
"""

import unittest
import time
from unittest.mock import patch, MagicMock
from umape_corrected import (
    TrustedAuthority, Vehicle, UAV, RSU, ProtocolOrchestrator
)
from crypto_ecc import UMAPEECCCrypto
from crypto_serialization import UMAPESerializer


class TestCredentialDistribution(unittest.TestCase):
    """Test TA-controlled credential distribution (paper model)."""
    
    def setUp(self):
        """Set up protocol entities for testing."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        self.ta.register_rsu("rsu_001")
        self.ta.register_uav("uav_001", "rsu_001")
        self.ta.register_vehicle("vehicle_001", "password")
        
        self.uav = UAV("uav_001", self.ta.registered_uavs["uav_001"])
    
    def test_ta_distributes_credential(self):
        """Test that TA distributes vehicle credential to UAV."""
        # Before: TA hasn't distributed credentials yet
        self.assertFalse(
            '_distributed_vehicle_credentials' in self.ta.registered_uavs["uav_001"],
            "TA should start with no distributed credentials"
        )
        
        # TA distributes credential
        result = self.ta.distribute_vehicle_credential_to_uav("uav_001", "vehicle_001")
        self.assertTrue(result, "TA should distribute credential successfully")
        
        # After: TA has the credential in its data store
        self.assertTrue(
            '_distributed_vehicle_credentials' in self.ta.registered_uavs["uav_001"],
            "TA should have _distributed_vehicle_credentials store"
        )
    
    def test_ta_rejects_nonexistent_vehicle(self):
        """Test that TA rejects credential distribution for nonexistent vehicle."""
        result = self.ta.distribute_vehicle_credential_to_uav("uav_001", "nonexistent_vehicle")
        self.assertFalse(result, "TA should reject nonexistent vehicle")
    
    def test_ta_rejects_nonexistent_uav(self):
        """Test that TA rejects credential distribution to nonexistent UAV."""
        result = self.ta.distribute_vehicle_credential_to_uav("nonexistent_uav", "vehicle_001")
        self.assertFalse(result, "TA should reject nonexistent UAV")
    
    def test_orchestrator_uses_ta_distribution(self):
        """Test that orchestrator delegates credential distribution to TA."""
        # Create full protocol setup
        vehicle_reg = self.ta.register_vehicle("vehicle_002", "password2")
        vehicle = Vehicle("vehicle_002", "password2", vehicle_reg)
        
        rsu = RSU("rsu_001", self.ta.registered_rsus["rsu_001"])
        rsu.set_shared_b(self.ta.registered_uavs["uav_001"]['b'])
        # Register UAV with RSU for Step 3a verification
        rsu.register_uav(
            self.ta.registered_uavs["uav_001"]['UID_k'],
            self.ta.registered_uavs["uav_001"]['A2']
        )
        
        # Orchestrator should call TA method
        orchestrator = ProtocolOrchestrator()
        result = orchestrator.orchestrate(
            vehicle, self.uav, rsu, self.ta,
            "uav_001", "rsu_001"
        )
        
        # Protocol should succeed (credential was distributed via TA)
        self.assertTrue(result['success'], "Protocol should succeed with TA credential distribution")


class TestIdentityEncoding(unittest.TestCase):
    """Test canonical identity encoding."""
    
    def setUp(self):
        """Set up serializer for testing."""
        self.serializer = UMAPESerializer()
    
    def test_short_identity_padded(self):
        """Test that short identifiers are padded to 32 bytes."""
        result = self.serializer.canonical_identity("short", 32)
        self.assertEqual(len(result), 32, "Short identifier should be padded to 32 bytes")
        self.assertTrue(result.startswith(b"short"), "Padding should preserve identifier")
    
    def test_exact_length_identity(self):
        """Test that 32-byte identifiers are not modified."""
        # Create exact 32-byte identifier
        exact_id = "x" * 32
        result = self.serializer.canonical_identity(exact_id, 32)
        self.assertEqual(len(result), 32)
        self.assertEqual(result, exact_id.encode('utf-8'))
    
    def test_long_identity_rejected(self):
        """Test that identifiers longer than 32 bytes are rejected.
        
        This prevents collision attacks where two different identifiers
        might produce the same 32-byte value through truncation.
        """
        long_id = "x" * 50
        with self.assertRaises(ValueError) as context:
            self.serializer.canonical_identity(long_id, 32)
        
        self.assertIn("exceeds maximum length", str(context.exception),
                      "Should reject long identifiers explicitly")
    
    def test_identity_consistency(self):
        """Test that same identifier always produces same bytes."""
        result1 = self.serializer.canonical_identity("vehicle_001", 32)
        result2 = self.serializer.canonical_identity("vehicle_001", 32)
        self.assertEqual(result1, result2, "Same identifier should always produce same bytes")
    
    def test_identity_used_in_step1(self):
        """Test that Vehicle Step 1 uses canonical identity."""
        # Set up entities
        ta = TrustedAuthority()
        ta.setup_phase()
        ta.register_rsu("rsu_001")
        ta.register_uav("uav_001", "rsu_001")
        vehicle_reg = ta.register_vehicle("vehicle_001", "password")
        
        vehicle = Vehicle("vehicle_001", "password", vehicle_reg)
        
        # Vehicle Step 1 should use canonical identity
        m1 = vehicle.initiate_authentication("uav_001")
        
        # M1 should be valid (AV2 computed with canonical identity)
        self.assertIn('AV2', m1, "M1 should contain AV2 (computed with canonical identity)")
        self.assertIn('AV1', m1)
        self.assertIn('AV3', m1)


class TestM4MessageFormat(unittest.TestCase):
    """Test M4 message format compliance (exactly 4 fields per paper)."""
    
    def setUp(self):
        """Set up protocol entities for testing."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        self.ta.register_rsu("rsu_001")
        self.ta.register_uav("uav_001", "rsu_001")
        vehicle_reg = self.ta.register_vehicle("vehicle_001", "password")
        
        self.vehicle = Vehicle("vehicle_001", "password", vehicle_reg)
        self.uav = UAV("uav_001", self.ta.registered_uavs["uav_001"])
        self.rsu = RSU("rsu_001", self.ta.registered_rsus["rsu_001"])
        self.rsu.set_shared_b(self.ta.registered_uavs["uav_001"]['b'])
        
        # Distribute credential
        self.ta.distribute_vehicle_credential_to_uav("uav_001", "vehicle_001")
    
    def test_m4_has_exactly_four_fields(self):
        """Test that M4 transmitted contains exactly 4 fields per paper spec."""
        # Run Steps 1-3 to get M3
        m1 = self.vehicle.initiate_authentication("uav_001")
        self.uav.verify_vehicle(m1, vehicle_id="vehicle_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        # Step 4: Get M4
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(
            self.uav, m3, self.rsu.UID_k, m2
        )
        
        # Verify field count
        expected_fields = {'AR1', 'AU1', 'AU4', 'timestamp'}
        actual_fields = set(m4_transmitted.keys())
        self.assertEqual(
            actual_fields, expected_fields,
            f"M4 should have exactly 4 fields: {expected_fields}, got {actual_fields}"
        )
    
    def test_m4_fields_are_bytes_or_valid_types(self):
        """Test that M4 fields have correct types."""
        # Run protocol to Step 4
        m1 = self.vehicle.initiate_authentication("uav_001")
        self.uav.verify_vehicle(m1, vehicle_id="vehicle_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(
            self.uav, m3, self.rsu.UID_k, m2
        )
        
        # Check field types
        self.assertIsInstance(m4_transmitted['AR1'], bytes, "AR1 should be bytes")
        self.assertIsInstance(m4_transmitted['AU1'], bytes, "AU1 should be bytes")
        self.assertIsInstance(m4_transmitted['AU4'], bytes, "AU4 should be bytes")
        self.assertIsInstance(m4_transmitted['timestamp'], (int, float), "timestamp should be numeric")


class TestAU4Tampering(unittest.TestCase):
    """Test that AU4 tampering in Step 5 is rejected."""
    
    def setUp(self):
        """Set up protocol entities for testing."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        self.ta.register_rsu("rsu_001")
        self.ta.register_uav("uav_001", "rsu_001")
        vehicle_reg = self.ta.register_vehicle("vehicle_001", "password")
        
        self.vehicle = Vehicle("vehicle_001", "password", vehicle_reg)
        self.uav = UAV("uav_001", self.ta.registered_uavs["uav_001"])
        self.rsu = RSU("rsu_001", self.ta.registered_rsus["rsu_001"])
        self.rsu.set_shared_b(self.ta.registered_uavs["uav_001"]['b'])
        
        # Distribute credential
        self.ta.distribute_vehicle_credential_to_uav("uav_001", "vehicle_001")
    
    def test_tampered_au4_rejected(self):
        """Test that tampered AU4 is detected and rejected in Step 5."""
        # Run Steps 1-4
        m1 = self.vehicle.initiate_authentication("uav_001")
        self.uav.verify_vehicle(m1, vehicle_id="vehicle_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(
            self.uav, m3, self.rsu.UID_k, m2
        )
        
        # Tamper with AU4
        m4_tampered = m4_transmitted.copy()
        m4_tampered['AU4'] = b'\x00' * 32
        
        # Step 5 should reject tampered AU4
        success, key = orchestrator._vehicle_step5(
            self.vehicle, m4_tampered
        )
        self.assertFalse(success, "Step 5 should reject tampered AU4")
        self.assertIsNone(key, "Should not derive session key on tampered AU4")
    
    def test_valid_au4_accepted(self):
        """Test that valid AU4 passes verification."""
        # Run full protocol to Step 4
        m1 = self.vehicle.initiate_authentication("uav_001")
        self.uav.verify_vehicle(m1, vehicle_id="vehicle_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(
            self.uav, m3, self.rsu.UID_k, m2
        )
        
        # Step 5 with valid M4
        success, key = orchestrator._vehicle_step5(
            self.vehicle, m4_transmitted
        )
        self.assertTrue(success, "Step 5 should succeed with valid AU4")
        self.assertIsNotNone(key, "Should derive session key with valid AU4")


class TestStaleM4Timestamp(unittest.TestCase):
    """Test that stale M4 timestamps are rejected."""
    
    def setUp(self):
        """Set up protocol entities for testing."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        self.ta.register_rsu("rsu_001")
        self.ta.register_uav("uav_001", "rsu_001")
        vehicle_reg = self.ta.register_vehicle("vehicle_001", "password")
        
        self.vehicle = Vehicle("vehicle_001", "password", vehicle_reg)
        self.uav = UAV("uav_001", self.ta.registered_uavs["uav_001"])
        self.rsu = RSU("rsu_001", self.ta.registered_rsus["rsu_001"])
        self.rsu.set_shared_b(self.ta.registered_uavs["uav_001"]['b'])
        
        # Distribute credential
        self.ta.distribute_vehicle_credential_to_uav("uav_001", "vehicle_001")
    
    def test_stale_m4_rejected(self):
        """Test that old M4 timestamp is rejected."""
        # Run Steps 1-4
        m1 = self.vehicle.initiate_authentication("uav_001")
        self.uav.verify_vehicle(m1, vehicle_id="vehicle_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(
            self.uav, m3, self.rsu.UID_k, m2
        )
        
        # Make timestamp stale (10 seconds old)
        m4_stale = m4_transmitted.copy()
        m4_stale['timestamp'] = time.time() - 10
        
        # Step 5 should reject with default window (5 seconds)
        success, key = orchestrator._vehicle_step5(
            self.vehicle, m4_stale, timestamp_window=5.0
        )
        self.assertFalse(success, "Step 5 should reject stale M4 timestamp")
        self.assertIsNone(key, "Should not derive key with stale timestamp")
    
    def test_fresh_m4_accepted(self):
        """Test that fresh M4 timestamp passes verification."""
        # Run Steps 1-4
        m1 = self.vehicle.initiate_authentication("uav_001")
        self.uav.verify_vehicle(m1, vehicle_id="vehicle_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(
            self.uav, m3, self.rsu.UID_k, m2
        )
        
        # M4 timestamp should be fresh (just created)
        success, key = orchestrator._vehicle_step5(
            self.vehicle, m4_transmitted, timestamp_window=5.0
        )
        self.assertTrue(success, "Step 5 should accept fresh M4 timestamp")
        self.assertIsNotNone(key, "Should derive key with fresh timestamp")


class TestSessionKeyAgreement(unittest.TestCase):
    """Test that UAV and Vehicle derive the same session key."""
    
    def setUp(self):
        """Set up protocol entities for testing."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        self.ta.register_rsu("rsu_001")
        self.ta.register_uav("uav_001", "rsu_001")
        vehicle_reg = self.ta.register_vehicle("vehicle_001", "password")
        
        self.vehicle = Vehicle("vehicle_001", "password", vehicle_reg)
        self.uav = UAV("uav_001", self.ta.registered_uavs["uav_001"])
        self.rsu = RSU("rsu_001", self.ta.registered_rsus["rsu_001"])
        self.rsu.set_shared_b(self.ta.registered_uavs["uav_001"]['b'])
        
        # Distribute credential
        self.ta.distribute_vehicle_credential_to_uav("uav_001", "vehicle_001")
    
    def test_session_keys_match(self):
        """Test that UAV and Vehicle derive identical session keys."""
        # Run full protocol through all 5 steps
        m1 = self.vehicle.initiate_authentication("uav_001")
        self.uav.verify_vehicle(m1, vehicle_id="vehicle_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(
            self.uav, m3, self.rsu.UID_k, m2
        )
        
        # Step 4 must succeed to reach Step 5
        self.assertIsNotNone(m4_transmitted, "Step 4 must produce M4 message")
        self.assertIn('session_key', m4_state, "Step 4 state must contain session_key")
        uav_key = m4_state['session_key']
        
        # Step 5: Vehicle derives session key from M4
        m5_success, vehicle_key = orchestrator._vehicle_step5(
            self.vehicle, m4_transmitted
        )
        
        # Both steps must succeed
        self.assertTrue(m5_success, "Vehicle Step 5 must succeed")
        self.assertIsNotNone(vehicle_key, "Vehicle must derive session key")
        
        # CRITICAL: Keys must match exactly
        self.assertEqual(
            uav_key, vehicle_key,
            "UAV and Vehicle must derive identical session keys"
        )
        self.assertEqual(
            uav_key.hex(), vehicle_key.hex(),
            "Session key agreement must hold (hex representation)"
        )


class TestStep4FailureHandling(unittest.TestCase):
    """Test that Step 4 failure stops protocol cleanly."""
    
    def setUp(self):
        """Set up protocol entities for testing."""
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        self.ta.register_rsu("rsu_001")
        self.ta.register_uav("uav_001", "rsu_001")
        vehicle_reg = self.ta.register_vehicle("vehicle_001", "password")
        
        self.vehicle = Vehicle("vehicle_001", "password", vehicle_reg)
        self.uav = UAV("uav_001", self.ta.registered_uavs["uav_001"])
        self.rsu = RSU("rsu_001", self.ta.registered_rsus["rsu_001"])
        self.rsu.set_shared_b(self.ta.registered_uavs["uav_001"]['b'])
        
        self.ta.distribute_vehicle_credential_to_uav("uav_001", "vehicle_001")
    
    def test_step4_rejects_stale_m3(self):
        """Test that Step 4 returns None on stale M3 timestamp."""
        # Run Steps 1-3
        m1 = self.vehicle.initiate_authentication("uav_001")
        self.uav.verify_vehicle(m1, vehicle_id="vehicle_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        # Make M3 timestamp stale (10 seconds old)
        m3['timestamp'] = time.time() - 10
        
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(
            self.uav, m3, self.rsu.UID_k, m2, timestamp_window=5.0
        )
        
        # Step 4 should return None on failure
        self.assertIsNone(m4_transmitted, "Step 4 should return None for stale M3")
        self.assertEqual(m4_state, {}, "Step 4 should return empty state on failure")
    
    def test_step4_rejects_bad_ar3(self):
        """Test that Step 4 returns None when AR3 verification fails."""
        # Run Steps 1-3
        m1 = self.vehicle.initiate_authentication("uav_001")
        self.uav.verify_vehicle(m1, vehicle_id="vehicle_001")
        m2 = self.uav.forward_to_rsu(m1, "rsu_001")
        self.rsu.verify_uav(m2)
        m3 = self.rsu.forward_to_uav(m2)
        
        # Tamper with AR3
        m3['AR3'] = b'\x00' * 32
        
        orchestrator = ProtocolOrchestrator()
        m4_transmitted, m4_state = orchestrator._uav_step4(
            self.uav, m3, self.rsu.UID_k, m2
        )
        
        # Step 4 should return None on AR3 verification failure
        self.assertIsNone(m4_transmitted, "Step 4 should return None when AR3 verification fails")
        self.assertEqual(m4_state, {}, "Step 4 should return empty state on failure")
    
    def test_orchestrator_stops_on_step4_failure(self):
        """Test that orchestrator.orchestrate() stops and skips Step 5 when Step 4 fails.
        
        Uses mock to force a deterministic Step 4 failure (stale M3 timestamp check),
        then verifies:
        1. orchestrate() returns unsuccessful result
        2. Error message references Step 4
        3. No session key is established
        4. _vehicle_step5() is never called
        """
        # Create separate entities for this test
        ta_fail = TrustedAuthority()
        ta_fail.setup_phase()
        ta_fail.register_rsu("rsu_fail")
        ta_fail.register_uav("uav_fail", "rsu_fail")
        vehicle_reg_fail = ta_fail.register_vehicle("vehicle_fail", "password")
        
        vehicle_fail = Vehicle("vehicle_fail", "password", vehicle_reg_fail)
        uav_fail = UAV("uav_fail", ta_fail.registered_uavs["uav_fail"])
        rsu_fail = RSU("rsu_fail", ta_fail.registered_rsus["rsu_fail"])
        rsu_fail.set_shared_b(ta_fail.registered_uavs["uav_fail"]['b'])
        rsu_fail.register_uav(
            ta_fail.registered_uavs["uav_fail"]['UID_k'],
            ta_fail.registered_uavs["uav_fail"]['A2']
        )
        
        # Distribute vehicle credential
        ta_fail.distribute_vehicle_credential_to_uav("uav_fail", "vehicle_fail")
        
        # Mock _uav_step4 to return (None, {}) to simulate Step 4 failure
        # This forces a deterministic failure path regardless of timing
        orchestrator = ProtocolOrchestrator()
        with patch.object(orchestrator, '_uav_step4', return_value=(None, {})):
            # Also mock _vehicle_step5 to verify it is NEVER called
            with patch.object(orchestrator, '_vehicle_step5') as mock_step5:
                result = orchestrator.orchestrate(
                    vehicle_fail, uav_fail, rsu_fail, ta_fail,
                    "uav_fail", "rsu_fail"
                )
        
        # Verify protocol fails
        self.assertFalse(result['success'], 
                        "Protocol must fail when Step 4 returns (None, {})")
        
        # Verify Step 4 failure is reported
        error_text = ' '.join(result.get('errors', []))
        self.assertIn('Step 4', error_text,
                     "Error must reference Step 4 failure")
        
        # Verify no session key was established
        self.assertIsNone(result['session_key'],
                         "No session key should be established on Step 4 failure")
        self.assertIsNone(result['uav_key'],
                         "No UAV key should be computed on Step 4 failure")
        self.assertIsNone(result['vehicle_key'],
                         "No vehicle key should be computed on Step 4 failure")
        
        # CRITICAL: Verify _vehicle_step5 was never called
        # This proves the orchestrator stops at Step 4 and does not proceed to Step 5
        mock_step5.assert_not_called()


if __name__ == '__main__':
    unittest.main()
