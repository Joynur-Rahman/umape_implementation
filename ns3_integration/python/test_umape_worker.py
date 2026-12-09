import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from umape_ns3_worker import UMAPEWorker


worker = UMAPEWorker()

operations = [
    "START",
]

results = []

result = worker.process({"operation": "START"})
results.append(result)

for operation, previous in [
    ("RECEIVE_M1", result),
]:
    result = worker.process({
        "operation": operation,
        "payload": previous["payload"]
    })
    results.append(result)

for operation in ["RECEIVE_M2", "RECEIVE_M3", "RECEIVE_M4"]:
    result = worker.process({
        "operation": operation,
        "payload": result["payload"]
    })
    results.append(result)

print("\n========== WORKER TEST RESULTS ==========")

for index, result in enumerate(results):
    print(
        f"Step {index + 1}: "
        f"OK={result['ok']}, "
        f"Message={result.get('message', 'FINAL')}, "
        f"Size={result.get('size', 'N/A')}"
    )

assert results[-1]["authentication"] == "SUCCESS"
assert results[-1]["session_key_match"] is True

print("\nWORKER TEST PASSED")
