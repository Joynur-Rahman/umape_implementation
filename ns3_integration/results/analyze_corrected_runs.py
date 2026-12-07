import csv
import json
import re
import statistics
from pathlib import Path

BASE = Path("ns3_integration/results/repeated_runs_corrected")

run_results = []
all_message_delays = []

total_sent = 0
total_received = 0
total_matched = 0

def get_stat(values):
    if not values:
        return {}

    return {
        "mean": statistics.mean(values),
        "std_dev": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min": min(values),
        "max": max(values),
        "median": statistics.median(values),
    }


for run_number in range(1, 31):

    run_id = f"{run_number:02d}"
    csv_path = BASE / f"run_{run_id}.csv"
    log_path = BASE / "logs" / f"run_{run_id}.log"

    if not csv_path.exists() or not log_path.exists():
        raise SystemExit(f"Missing CSV or log for run {run_id}")

    with csv_path.open(newline="") as f:
        rows = list(csv.DictReader(f))

    if len(rows) != 4:
        raise SystemExit(f"Expected 4 messages in run {run_id}")

    expected = {
        "M1": ("Vehicle", "UAV"),
        "M2": ("UAV", "RSU"),
        "M3": ("RSU", "UAV"),
        "M4": ("UAV", "Vehicle"),
    }

    for row in rows:
        name = row["Message"]

        if name not in expected:
            raise SystemExit(f"Unexpected message {name} in run {run_id}")

        if (row["Sender"], row["Receiver"]) != expected[name]:
            raise SystemExit(f"Incorrect sender/receiver for {name} in run {run_id}")

    delays = [
        float(row["DelayMs"])
        for row in rows
        if int(row["Received"]) == 1
    ]

    sent = sum(int(row["Sent"]) for row in rows)
    received = sum(int(row["Received"]) for row in rows)
    matched = sum(int(row["PayloadMatch"]) for row in rows)

    if matched > received:
        raise SystemExit(f"Invalid payload-match count in run {run_id}")

    log = log_path.read_text()

    duration_match = re.search(
        r"Measurement duration:\s*([0-9.]+)\s*seconds", log
    )

    throughput_match = re.search(
        r"Application payload throughput:\s*([0-9.]+)\s*Mbps", log
    )

    if not duration_match or not throughput_match:
        raise SystemExit(f"Missing duration or throughput in run {run_id}")

    duration = float(duration_match.group(1))
    throughput = float(throughput_match.group(1))

    if duration <= 0:
        raise SystemExit(f"Invalid measurement duration in run {run_id}")

    average_delay = statistics.mean(delays) if delays else None

    total_sent += sent
    total_received += received
    total_matched += matched
    all_message_delays.extend(delays)

    run_results.append({
        "Run": run_id,
        "MessagesSent": sent,
        "MessagesReceived": received,
        "PayloadMatches": matched,
        "PDR_Percent": 100 * received / sent if sent else 0,
        "PayloadIntegrity_Percent": (
            100 * matched / received if received else 0
        ),
        "AverageDelayMs": average_delay,
        "MeasurementDurationSeconds": duration,
        "ThroughputMbps": throughput,
    })


# Per-run CSV
summary_path = BASE / "per_run_summary.csv"

with summary_path.open("w", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=run_results[0].keys()
    )
    writer.writeheader()
    writer.writerows(run_results)


# Aggregate statistics
run_averages = [
    r["AverageDelayMs"]
    for r in run_results
    if r["AverageDelayMs"] is not None
]

throughputs = [r["ThroughputMbps"] for r in run_results]
durations = [r["MeasurementDurationSeconds"] for r in run_results]

aggregate = {
    "number_of_runs": len(run_results),
    "total_messages_sent": total_sent,
    "total_messages_received": total_received,
    "total_payload_matches": total_matched,
    "overall_pdr_percent": (
        100 * total_received / total_sent if total_sent else 0
    ),
    "overall_payload_integrity_percent": (
        100 * total_matched / total_received if total_received else 0
    ),
    "message_delay_ms": get_stat(all_message_delays),
    "run_average_delay_ms": get_stat(run_averages),
    "throughput_mbps": get_stat(throughputs),
    "measurement_duration_seconds": get_stat(durations),
}

json_path = BASE / "aggregate_summary.json"
json_path.write_text(json.dumps(aggregate, indent=4))


# Display results
print("\n========== CORRECTED 30-RUN UMAPE RESULTS ==========")

print("Runs:", len(run_results))
print("Messages sent:", total_sent)
print("Messages received:", total_received)
print("Payload matches:", total_matched)
print(f"Overall PDR: {aggregate['overall_pdr_percent']:.2f}%")
print(
    "Payload integrity: "
    f"{aggregate['overall_payload_integrity_percent']:.2f}%"
)

for title, key in [
    ("MESSAGE DELAY (ms)", "message_delay_ms"),
    ("RUN-AVERAGE DELAY (ms)", "run_average_delay_ms"),
    ("APPLICATION THROUGHPUT (Mbps)", "throughput_mbps"),
    ("MEASUREMENT DURATION (seconds)", "measurement_duration_seconds"),
]:
    stats = aggregate[key]

    print(f"\n========== {title} ==========")
    print(f"Mean: {stats['mean']:.6f}")
    print(f"Standard deviation: {stats['std_dev']:.6f}")
    print(f"Minimum: {stats['min']:.6f}")
    print(f"Maximum: {stats['max']:.6f}")
    print(f"Median: {stats['median']:.6f}")

print("\nGenerated:")
print(summary_path)
print(json_path)
