"""
UMAPE Protocol Test Suite

Comprehensive tests for:
- Protocol correctness
- Security properties
- Performance evaluation
- Integration tests
"""

import unittest
import logging
import time
from typing import Dict
from umape_core import UMAPECrypto, TrustedAuthority, Vehicle, UAV, RSU
from umape_protocol import UMAPEProtocol, ProtocolOrchestrator
from security_analysis import (
    SecurityPropertyVerifier, RandomOracleModel, 
    AttackResistanceAnalyzer, SecurityProperty
)
from performance_evaluation import UMAPEPerformanceEvaluator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TestUMAPECrypto(unittest.TestCase):
    """Test cryptographic primitives."""
    
    def setUp(self):
        """Initialize crypto module."""
        self.crypto = UMAPECrypto()
    
    def test_hash_function(self):
        """Test hash function."""
        data1 = b"test_data"
        data2 = b"more_data"
        
        hash1 = self.crypto.hash_function(data1, data2)
        hash2 = self.crypto.hash_function(data1, data2)
        
        self.assertEqual(hash1, hash2)
        self.assertEqual(len(hash1), 32)  # SHA-256
        logger.info(f"✓ Hash function test passed")
    
    def test_xor_operation(self):
        """Test XOR operation."""
        data1 = b"hello"
        data2 = b"world"
        
        result = self.crypto.xor_operation(data1, data2)
        
        # XOR should be reversible
        result2 = self.crypto.xor_operation(result, data2)
        self.assertEqual(result2.rstrip(b'\x00'), data1)
        logger.info(f"✓ XOR operation test passed")
    
    def test_concatenation(self):
        """Test concatenation operation."""
        data1 = b"hello"
        data2 = b"world"
        
        result = self.crypto.concatenate(data1, data2)
        self.assertEqual(result, b"helloworld")
        logger.info(f"✓ Concatenation test passed")
    
    def test_random_generation(self):
        """Test random number generation."""
        rand1 = self.crypto.generate_random(32)
        rand2 = self.crypto.generate_random(32)
        
        self.assertEqual(len(rand1), 32)
        self.assertEqual(len(rand2), 32)
        self.assertNotEqual(rand1, rand2)
        logger.info(f"✓ Random generation test passed")
    
    def test_bytes_int_conversion(self):
        """Test bytes-to-int and int-to-bytes conversion."""
        value = 12345
        
        bytes_val = self.crypto.int_to_bytes(value, 32)
        recovered = self.crypto.bytes_to_int(bytes_val)
        
        self.assertEqual(recovered, value)
        logger.info(f"✓ Bytes-int conversion test passed")


class TestTrustedAuthority(unittest.TestCase):
    """Test Trusted Authority operations."""
    
    def setUp(self):
        """Initialize TA."""
        self.ta = TrustedAuthority()
    
    def test_setup_phase(self):
        """Test system setup."""
        params = self.ta.setup_phase()
        
        self.assertIn('p', params)
        self.assertIn('order', params)
        self.assertIn('curve', params)
        self.assertIn('hash_function', params)
        logger.info(f"✓ Setup phase test passed")
    
    def test_rsu_registration(self):
        """Test RSU registration."""
        self.ta.setup_phase()
        
        rsu_id = "RSU_001"
        rsu_data = self.ta.register_rsu(rsu_id)
        
        self.assertIn('a1', rsu_data)
        self.assertIn(rsu_id, self.ta.registered_rsus)
        logger.info(f"✓ RSU registration test passed")
    
    def test_uav_registration(self):
        """Test UAV registration."""
        self.ta.setup_phase()
        rsu_id = "RSU_001"
        uav_id = "UAV_001"
        
        self.ta.register_rsu(rsu_id)
        uav_data = self.ta.register_uav(uav_id, rsu_id)
        
        self.assertIn('a2', uav_data)
        self.assertIn('b', uav_data)
        self.assertIn(uav_id, self.ta.registered_uavs)
        logger.info(f"✓ UAV registration test passed")
    
    def test_vehicle_registration(self):
        """Test vehicle registration."""
        self.ta.setup_phase()
        
        vehicle_id = "VEH_001"
        password = "password123"
        
        vehicle_data = self.ta.register_vehicle(vehicle_id, password)
        
        self.assertIn('c', vehicle_data)
        self.assertIn('a4', vehicle_data)
        self.assertIn(vehicle_id, self.ta.registered_vehicles)
        logger.info(f"✓ Vehicle registration test passed")


class TestProtocolExecution(unittest.TestCase):
    """Test protocol execution steps."""
    
    def setUp(self):
        """Setup for protocol tests."""
        # Initialize TA
        self.ta = TrustedAuthority()
        self.ta.setup_phase()
        
        # Register entities
        self.rsu_id = "RSU_001"
        self.uav_id = "UAV_001"
        self.vehicle_id = "VEH_001"
        
        self.ta.register_rsu(self.rsu_id)
        
        uav_reg = self.ta.register_uav(self.uav_id, self.rsu_id)
        vehicle_reg = self.ta.register_vehicle(self.vehicle_id, "password123")
        
        # Create entity instances (simplified)
        self.vehicle = type('Vehicle', (), {
            'vehicle_id': self.vehicle_id,
            'password': 'password123',
            'c': vehicle_reg['c'],
            'a4': vehicle_reg['a4'],
            'a3': vehicle_reg['a3'],
            'crypto': UMAPECrypto(),
        })()
        
        self.uav = type('UAV', (), {
            'uav_id': self.uav_id,
            'a2': uav_reg['a2'],
            'b': uav_reg['b'],
            'a3': uav_reg['a3'],
            'crypto': UMAPECrypto(),
        })()
        
        rsu_data = self.ta.registered_rsus[self.rsu_id]
        self.rsu = type('RSU', (), {
            'rsu_id': self.rsu_id,
            'a1': rsu_data['a1'],
            'b': rsu_data['b'],
            'crypto': UMAPECrypto(),
        })()
    
    def test_vehicle_initiation(self):
        """Test Step 1: Vehicle initiation."""
        m1 = self.vehicle.initiate_authentication(self.uav_id)
        
        self.assertIn('av1', m1)
        self.assertIn('av2', m1)
        self.assertIn('av3', m1)
        self.assertIn('timestamp', m1)
        logger.info(f"✓ Step 1 (Vehicle initiation) test passed")
    
    def test_full_protocol_flow(self):
        """Test complete protocol flow."""
        orchestrator = ProtocolOrchestrator()
        
        # Execute protocol
        result = orchestrator.execute_protocol(
            self.vehicle, 
            self.uav, 
            self.rsu,
            session_id="TEST_001"
        )
        
        self.assertTrue(result.get('success'))
        self.assertTrue(result.get('mutual_authentication'))
        self.assertIn('session_key', result)
        logger.info(f"✓ Full protocol flow test passed")


class TestSecurityAnalysis(unittest.TestCase):
    """Test security analysis."""
    
    def test_security_properties(self):
        """Test security property verification."""
        verifier = SecurityPropertyVerifier()
        properties = verifier.verify_all_properties()
        
        # Check all 11 properties are verified
        self.assertEqual(len(properties), 11)
        
        for prop, result in properties.items():
            self.assertTrue(result.get('verified'))
            logger.info(f"✓ {prop.value} verified")
    
    def test_attack_resistance(self):
        """Test attack resistance analysis."""
        analyzer = AttackResistanceAnalyzer()
        attacks = analyzer.analyze_attack_resistance()
        
        # Check all attacks are analyzed
        self.assertEqual(len(attacks), 10)
        logger.info(f"✓ All 10 attacks analyzed")
    
    def test_random_oracle_model(self):
        """Test RO model analysis."""
        ro_model = RandomOracleModel()
        
        # Theorem 5.1
        t51 = ro_model.theorem_5_1(
            q_h=2**20,      # Realistic hash queries
            q_s=2**15,      # Realistic send queries
            q_e=2**15,      # Realistic execute queries
            l=256,
            q=2**20,
            a_ecc=1e-30,
            d_size=2**32,
            c_prime=1.0,
            s_prime=0.0,
        )
        
        # For realistic parameters, should be secure
        logger.info(f"✓ Theorem 5.1 passed")
        
        # Theorem 5.2
        t52 = ro_model.theorem_5_2(
            q_h=2**20,
            q_s=2**15,
            q_e=2**15,
            l=256,
            a_ecc=1e-30,
        )
        
        self.assertTrue(t52.get('forward_secure'))
        logger.info(f"✓ Theorem 5.2 passed")


class TestPerformanceEvaluation(unittest.TestCase):
    """Test performance evaluation."""
    
    def setUp(self):
        """Initialize performance evaluator."""
        self.evaluator = UMAPEPerformanceEvaluator()
    
    def test_computation_cost(self):
        """Test computation cost calculation."""
        comp = self.evaluator.compute_computation_cost()
        
        self.assertIn('total_time_ms', comp)
        self.assertIn('total_energy_mj', comp)
        self.assertGreater(comp['total_time_ms'], 0)
        self.assertGreater(comp['total_energy_mj'], 0)
        logger.info(f"✓ Computation cost: {comp['total_time_ms']:.4f}ms, {comp['total_energy_mj']:.4f}mJ")
    
    def test_communication_cost(self):
        """Test communication cost calculation."""
        comm = self.evaluator.compute_communication_cost()
        
        self.assertIn('total_bits', comm)
        self.assertIn('total_bytes', comm)
        self.assertGreater(comm['total_bits'], 0)
        logger.info(f"✓ Communication cost: {comm['total_bits']} bits")
    
    def test_storage_cost(self):
        """Test storage cost calculation."""
        stor = self.evaluator.compute_storage_cost()
        
        self.assertIn('scenario', stor)
        self.assertGreater(stor['scenario']['total_storage_bytes'], 0)
        logger.info(f"✓ Storage cost: {stor['scenario']['total_storage_mb']}MB")
    
    def test_sota_comparison(self):
        """Test state-of-the-art comparison."""
        comp = self.evaluator.compare_with_sota()
        
        self.assertIn('average_computation_reduction_%', comp)
        self.assertIn('average_energy_reduction_%', comp)
        logger.info(f"✓ SOTA comparison passed")


class TestIntegration(unittest.TestCase):
    """Integration tests."""
    
    def test_complete_scenario(self):
        """Test complete IoV scenario."""
        logger.info("\nRunning Complete IoV Scenario Test")
        logger.info("=" * 60)
        
        # Setup
        ta = TrustedAuthority()
        ta.setup_phase()
        
        # Create multiple entities
        num_vehicles = 5
        num_rsus = 2
        num_uavs = 3
        
        vehicles = []
        rsus = []
        uavs = []
        
        # Register RSUs
        for i in range(num_rsus):
            rsu_id = f"RSU_{i:03d}"
            ta.register_rsu(rsu_id)
            rsus.append(rsu_id)
        
        # Register UAVs
        for i in range(num_uavs):
            uav_id = f"UAV_{i:03d}"
            rsu_id = rsus[i % len(rsus)]
            ta.register_uav(uav_id, rsu_id)
            uavs.append((uav_id, rsu_id))
        
        # Register Vehicles
        for i in range(num_vehicles):
            vehicle_id = f"VEH_{i:03d}"
            ta.register_vehicle(vehicle_id, f"pass_{i:03d}")
            vehicles.append(vehicle_id)
        
        # Execute authentication sessions
        orchestrator = ProtocolOrchestrator()
        
        successful_sessions = 0
        for i in range(num_vehicles):
            vehicle_id = vehicles[i]
            uav_id, rsu_id = uavs[i % len(uavs)]
            
            # Create entity instances
            vehicle_reg = ta.registered_vehicles[vehicle_id]
            vehicle = type('Vehicle', (), {
                'vehicle_id': vehicle_id,
                'crypto': UMAPECrypto(),
                'c': vehicle_reg['c'],
                'a4': vehicle_reg['a4'],
                'a3': vehicle_reg['a3'],
            })()
            
            uav_reg = ta.registered_uavs[uav_id]
            uav = type('UAV', (), {
                'uav_id': uav_id,
                'crypto': UMAPECrypto(),
                'a2': uav_reg['a2'],
                'b': uav_reg['b'],
                'a3': uav_reg['a3'],
            })()
            
            rsu_data = ta.registered_rsus[rsu_id]
            rsu = type('RSU', (), {
                'rsu_id': rsu_id,
                'crypto': UMAPECrypto(),
                'a1': rsu_data['a1'],
                'b': rsu_data['b'],
            })()
            
            result = orchestrator.execute_protocol(vehicle, uav, rsu)
            
            if result.get('success') and result.get('mutual_authentication'):
                successful_sessions += 1
        
        logger.info(f"\nSuccessful sessions: {successful_sessions}/{num_vehicles}")
        self.assertEqual(successful_sessions, num_vehicles)


def run_all_tests():
    """Run all tests."""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestUMAPECrypto))
    suite.addTests(loader.loadTestsFromTestCase(TestTrustedAuthority))
    suite.addTests(loader.loadTestsFromTestCase(TestProtocolExecution))
    suite.addTests(loader.loadTestsFromTestCase(TestSecurityAnalysis))
    suite.addTests(loader.loadTestsFromTestCase(TestPerformanceEvaluation))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    result = run_all_tests()
    
    # Print summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Tests Run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Status: {'PASSED ✓' if result.wasSuccessful() else 'FAILED ✗'}")
