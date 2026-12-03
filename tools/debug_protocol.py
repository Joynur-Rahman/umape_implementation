"""Quick debug of protocol flow."""
from umape_corrected import TrustedAuthority, Vehicle, UAV, RSU, ProtocolOrchestrator

try:
    ta = TrustedAuthority()
    ta.setup_phase()
    print("Setup complete")
    
    ta.register_rsu("rsu_001")
    print("RSU registered")
    
    uav_reg = ta.register_uav("uav_001", "rsu_001")
    print("UAV registered")
    
    vehicle_reg = ta.register_vehicle("vehicle_001", "password")
    print("Vehicle registered")
    
    vehicle = Vehicle("vehicle_001", "password", vehicle_reg)
    print("Vehicle instance created")
    
    uav = UAV("uav_001", ta.registered_uavs["uav_001"])
    print("UAV instance created")
    
    # Create RSU and register the UAV with it for verification
    rsu = RSU("rsu_001", ta.registered_rsus["rsu_001"], registered_uavs={})
    rsu.set_shared_b(ta.registered_uavs["uav_001"]["b"])
    
    # Register UAV with RSU for A2 verification (Phase 2 fix)
    rsu.register_uav(ta.registered_uavs["uav_001"]["UID_k"], ta.registered_uavs["uav_001"]["A2"])
    print("RSU instance created and UAV registered with it")
    
    orchestrator = ProtocolOrchestrator()
    result = orchestrator.orchestrate(vehicle, uav, rsu, ta, "uav_001", "rsu_001")
    
    print(f"\nProtocol result:")
    print(f"  Success: {result['success']}")
    print(f"  Session key match: {result['session_key_match']}")
    print(f"  Session key: {result['session_key'][:16] if result['session_key'] else 'None'}...")
    print(f"  Errors: {result['errors']}")
    
except Exception as e:
    import traceback
    print(f"Error: {e}")
    traceback.print_exc()
