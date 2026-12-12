import sys
import json
import time
import base64
import socketserver
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from umape_corrected import (
    TrustedAuthority,
    Vehicle,
    UAV,
    RSU,
    ProtocolOrchestrator,
)
from umape_compact_serialization import UMAPECompactSerializer


HOST = "127.0.0.1"
PORT = 8765
TIMESTAMP_WINDOW = 30.0


class UMAPEWorker:
    def __init__(self):
        self.initialized = False
        self.messages = {}
        self.session_key_uav = None
        self.session_key_vehicle = None
        self.timings = {}

    def initialize(self):
        print("[WORKER] Initializing UMAPE entities...", flush=True)

        self.ta = TrustedAuthority()
        self.ta.setup_phase()

        self.rsu_id = "rsu_001"
        self.uav_id = "uav_001"
        self.vehicle_id = "vehicle_001"

        self.ta.register_rsu(self.rsu_id)
        self.ta.register_uav(self.uav_id, self.rsu_id)

        vehicle_reg = self.ta.register_vehicle(
            self.vehicle_id, "password"
        )

        self.vehicle = Vehicle(
            self.vehicle_id, "password", vehicle_reg
        )

        self.uav = UAV(
            self.uav_id,
            self.ta.registered_uavs[self.uav_id]
        )

        self.rsu = RSU(
            self.rsu_id,
            self.ta.registered_rsus[self.rsu_id],
            registered_uavs={}
        )

        self.rsu.set_shared_b(
            self.ta.registered_uavs[self.uav_id]["b"]
        )

        self.rsu.register_uav(
            self.ta.registered_uavs[self.uav_id]["UID_k"],
            self.ta.registered_uavs[self.uav_id]["A2"]
        )

        if not self.ta.distribute_vehicle_credential_to_uav(
            self.uav_id, self.vehicle_id
        ):
            raise RuntimeError("Credential distribution failed")

        self.uav._distributed_vehicle_credentials = (
            self.ta.registered_uavs[self.uav_id][
                "_distributed_vehicle_credentials"
            ]
        )

        self.orchestrator = ProtocolOrchestrator()
        self.initialized = True

        print("[WORKER] Entities initialized.", flush=True)

    @staticmethod
    def encode_message(name, message):
        raw = UMAPECompactSerializer.pack(name, message)
        return base64.b64encode(raw).decode("ascii")

    @staticmethod
    def decode_message(name, encoded):
        raw = base64.b64decode(encoded, validate=True)
        return UMAPECompactSerializer.unpack(name, raw)

    @staticmethod
    def timed(function):
        start = time.perf_counter()
        result = function()
        elapsed = (time.perf_counter() - start) * 1000
        return result, elapsed

    def process(self, request):
        operation = request.get("operation")

        if operation == "START":
            if self.initialized:
                raise RuntimeError("Worker already initialized")

            self.initialize()

            m1, elapsed = self.timed(
                lambda: self.vehicle.initiate_authentication(
                    self.uav_id
                )
            )

            self.timings["generate_M1"] = elapsed
            self.messages["M1"] = m1

            return {
                "ok": True,
                "message": "M1",
                "payload": self.encode_message("M1", m1),
                "size": len(
                    UMAPECompactSerializer.pack("M1", m1)
                ),
                "processing_ms": elapsed,
            }

        if not self.initialized:
            raise RuntimeError("Send START before other operations")

        encoded = request.get("payload")

        if not encoded:
            raise ValueError("Missing payload")

        # UAV receives M1 and authenticates the vehicle.
        if operation == "RECEIVE_M1":
            m1 = self.decode_message("M1", encoded)

            verified, elapsed = self.timed(
                lambda: self.uav.verify_vehicle(
                    m1,
                    self.vehicle_id,
                    TIMESTAMP_WINDOW
                )
            )

            self.timings["verify_vehicle_at_UAV"] = elapsed

            if not verified:
                raise RuntimeError("Vehicle authentication failed at UAV")

            m2, elapsed = self.timed(
                lambda: self.uav.forward_to_rsu(
                    m1, self.rsu_id
                )
            )

            self.timings["generate_M2"] = elapsed
            self.messages["M2"] = m2

            processing_ms = (
                self.timings["verify_vehicle_at_UAV"]
                + self.timings["generate_M2"]
            )

            print("[WORKER] M1 verified by UAV; M2 generated.",
                  flush=True)

            return {
                "ok": True,
                "message": "M2",
                "payload": self.encode_message("M2", m2),
                "size": len(
                    UMAPECompactSerializer.pack("M2", m2)
                ),
                "processing_ms": processing_ms
            }

        # RSU receives M2 and authenticates the UAV.
        if operation == "RECEIVE_M2":
            m2 = self.decode_message("M2", encoded)

            verified, elapsed = self.timed(
                lambda: self.rsu.verify_uav(
                    m2, TIMESTAMP_WINDOW
                )
            )

            self.timings["verify_UAV_at_RSU"] = elapsed

            if not verified:
                raise RuntimeError("UAV authentication failed at RSU")

            m3, elapsed = self.timed(
                lambda: self.rsu.forward_to_uav(m2)
            )

            self.timings["generate_M3"] = elapsed
            processing_ms = (
                self.timings["verify_UAV_at_RSU"]
                + self.timings["generate_M3"]
            )
            self.messages["M2"] = m2
            self.messages["M3"] = m3

            print("[WORKER] M2 verified by RSU; M3 generated.",
                  flush=True)

            return {
                "ok": True,
                "message": "M3",
                "payload": self.encode_message("M3", m3),
                "size": len(
                    UMAPECompactSerializer.pack("M3", m3)
                ),
                "processing_ms": processing_ms
            }

        # UAV receives M3 and computes its session key.
        if operation == "RECEIVE_M3":
            m3 = self.decode_message("M3", encoded)
            m2 = self.messages.get("M2")

            if m2 is None:
                raise RuntimeError("Missing retained M2 state")

            result, elapsed = self.timed(
                lambda: self.orchestrator._uav_step4(
                    self.uav,
                    m3,
                    self.rsu.UID_k,
                    m2,
                    TIMESTAMP_WINDOW
                )
            )

            self.timings["generate_M4"] = elapsed

            m4, state = result

            if m4 is None:
                raise RuntimeError("UAV Step 4 verification failed")

            self.session_key_uav = state["session_key"]
            self.messages["M4"] = m4

            print("[WORKER] M3 verified by UAV; M4 generated.",
                  flush=True)

            return {
                "ok": True,
                "message": "M4",
                "payload": self.encode_message("M4", m4),
                "size": len(
                    UMAPECompactSerializer.pack("M4", m4)
                ),
                "processing_ms": elapsed
            }

        # Vehicle receives M4 and verifies the final authentication.
        if operation == "RECEIVE_M4":
            m4 = self.decode_message("M4", encoded)

            result, elapsed = self.timed(
                lambda: self.orchestrator._vehicle_step5(
                    self.vehicle,
                    m4,
                    TIMESTAMP_WINDOW
                )
            )

            self.timings["verify_M4_at_vehicle"] = elapsed

            success, vehicle_key = result

            if not success:
                raise RuntimeError("Vehicle Step 5 verification failed")

            self.session_key_vehicle = vehicle_key

            key_match = (
                self.session_key_uav is not None
                and self.session_key_uav == self.session_key_vehicle
            )

            if not key_match:
                raise RuntimeError("Session key agreement failed")

            print("[WORKER] M4 verified by Vehicle.", flush=True)
            print("[WORKER] SESSION KEY AGREEMENT VERIFIED.",
                  flush=True)

            return {
                "ok": True,
                "authentication": "SUCCESS",
                "session_key_match": True,
                "timings_ms": self.timings,
                "processing_ms": elapsed
            }

        raise ValueError(f"Unknown operation: {operation}")


WORKER = UMAPEWorker()


class RequestHandler(socketserver.StreamRequestHandler):
    def handle(self):
        for raw_line in self.rfile:
            try:
                request = json.loads(raw_line.decode("utf-8"))
                response = WORKER.process(request)
            except Exception as exc:
                response = {
                    "ok": False,
                    "error": str(exc)
                }

                print(f"[WORKER ERROR] {exc}", flush=True)

            self.wfile.write(
                (json.dumps(response) + "\n").encode("utf-8")
            )
            self.wfile.flush()


class ThreadedServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    print(
        f"[WORKER] Listening on {HOST}:{PORT}",
        flush=True
    )

    with ThreadedServer((HOST, PORT), RequestHandler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
