import sys
import json
import time
import hashlib
from pathlib import Path
from umape_compact_serialization import UMAPECompactSerializer

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from umape_corrected import (
    TrustedAuthority,
    Vehicle,
    UAV,
    RSU,
    ProtocolOrchestrator,
)
from crypto_serialization import UMAPESerializer


OUTPUT = ROOT / "ns3_integration" / "results"
PAYLOAD_DIR = OUTPUT / "payloads"

OUTPUT.mkdir(parents=True, exist_ok=True)
PAYLOAD_DIR.mkdir(parents=True, exist_ok=True)


def main():
    print("Initializing UMAPE entities...")

    # 1. Trusted Authority setup
    ta = TrustedAuthority()
    ta.setup_phase()

    rsu_id = "rsu_001"
    uav_id = "uav_001"
    vehicle_id = "vehicle_001"

    ta.register_rsu(rsu_id)
    ta.register_uav(uav_id, rsu_id)

    vehicle_reg = ta.register_vehicle(vehicle_id, "password")

    # 2. Create network entities
    vehicle = Vehicle(vehicle_id, "password", vehicle_reg)
    uav = UAV(uav_id, ta.registered_uavs[uav_id])

    rsu = RSU(
        rsu_id,
        ta.registered_rsus[rsu_id],
        registered_uavs={}
    )

    rsu.set_shared_b(ta.registered_uavs[uav_id]["b"])

    rsu.register_uav(
        ta.registered_uavs[uav_id]["UID_k"],
        ta.registered_uavs[uav_id]["A2"]
    )

    assert ta.distribute_vehicle_credential_to_uav(
        uav_id, vehicle_id
    )

    uav._distributed_vehicle_credentials = (
        ta.registered_uavs[uav_id]["_distributed_vehicle_credentials"]
    )

    orchestrator = ProtocolOrchestrator()
    serializer = UMAPESerializer()

    timings = {}
    messages = {}

    def measure(name, function):
        start = time.perf_counter()
        result = function()
        timings[name] = (time.perf_counter() - start) * 1000
        return result

    print("Generating and verifying UMAPE messages...")

    # M1: Vehicle -> UAV
    m1 = measure(
        "generate_M1",
        lambda: vehicle.initiate_authentication(uav_id)
    )

    assert measure(
        "verify_vehicle_at_UAV",
        lambda: uav.verify_vehicle(m1, vehicle_id)
    )

    # M2: UAV -> RSU
    m2 = measure(
        "generate_M2",
        lambda: uav.forward_to_rsu(m1, rsu_id)
    )

    assert measure(
        "verify_UAV_at_RSU",
        lambda: rsu.verify_uav(m2)
    )

    # M3: RSU -> UAV
    m3 = measure(
        "generate_M3",
        lambda: rsu.forward_to_uav(m2)
    )

    # M4: UAV -> Vehicle
    m4, m4_state = measure(
        "generate_M4",
        lambda: orchestrator._uav_step4(
            uav, m3, rsu.UID_k, m2
        )
    )

    if m4 is None:
        raise RuntimeError("UMAPE Step 4 failed: M4 was not generated")

    success, vehicle_key = measure(
        "verify_M4_at_vehicle",
        lambda: orchestrator._vehicle_step5(vehicle, m4)
    )

    if not success:
        raise RuntimeError("UMAPE Step 5 failed")

    if m4_state["session_key"] != vehicle_key:
        raise RuntimeError("Session key mismatch")

    print("UMAPE authentication successful.")
    print("Session key agreement: VERIFIED")

    # Serialize the actual protocol messages.
    protocol_messages = {
        "M1": m1,
        "M2": m2,
        "M3": m3,
        "M4": m4,
    }
    print("\n========== MESSAGE FIELD ANALYSIS ==========")

    for message_name, message in protocol_messages.items():
    	print(f"\n{message_name}:")

    	for field_name, value in message.items():
        	print(
            		f"  {field_name}: "
            		f"type={type(value).__name__}, "
            		f"length={len(value) if isinstance(value, bytes) else 'N/A'}, "
            		f"value={value.hex() if isinstance(value, bytes) else value}"
        	)

    manifest = {
        "protocol": "UMAPE",
        "integration_mode": "trace_driven",
        "session_key_match": True,
        "messages": {},
        "crypto_timings_ms": timings,
        "total_crypto_computation_ms": sum(timings.values()),
    }

    for name, message in protocol_messages.items():

    	payload = UMAPECompactSerializer.pack(name, message)

    	# Verify decoding
    	decoded = UMAPECompactSerializer.unpack(name, payload)

    	for field in UMAPECompactSerializer.SCHEMAS[name]:
        	assert decoded[field] == message[field], (
            		f"{name}: field mismatch for {field}"
        	)

    	assert abs(
        	decoded["timestamp"] - message["timestamp"]
    	) < 1e-6

    	filename = f"{name}.bin"
    	payload_path = PAYLOAD_DIR / filename
    	payload_path.write_bytes(payload)

    	manifest["messages"][name] = {
        	"filename": filename,
        	"size_bytes": len(payload),
        	"sha256": hashlib.sha256(payload).hexdigest(),
    	}

    	print(
        	f"{name}: {len(payload)} compact bytes "
        	f"-> {payload_path}"
    	)

    manifest_path = OUTPUT / "umape_ns3_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=4))

    print("\nExport completed.")
    print("Manifest:", manifest_path)
    print("Payload directory:", PAYLOAD_DIR)


if __name__ == "__main__":
    main()
