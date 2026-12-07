import csv
import glob
import os
import statistics

BASE = "ns3_integration/results/repeated_runs"

files = sorted(
    glob.glob(os.path.join(BASE, "run_*.csv"))
)

if len(files) != 30:
    raise SystemExit(
        f"Expected 30 CSV files, found {len(files)}. Check your results."
    )

run_results = []
message_delays = []

total_sent = 0
total_received = 0
total_matched = 0

for file in files:
    with open(file, newline="") as f:
        rows = list(csv.DictReader(f))

    if len(rows) != 4:
        raise SystemExit(f"Expected 4 message rows in {file}")

    delays = [
        float(row["DelayMs"])
        for row in rows
        if int(row["Received"]) == 1
    ]

    sent = sum(int(row["Sent"]) for row in rows)
    received = sum(int(row["Received"]) for row in rows)
    matched = sum(int(row["PayloadMatch"]) for row in rows)

    average = statistics.mean(delays) if delays else None

    total_sent += sent
    total_received += received
    total_matched += matched
    message_delays.extend(delays)

    run_results.append({
        "Run": os.path.basename(file).replace(".csv", ""),
        "MessagesSent": sent,
        "MessagesReceived": received,
        "PayloadMatches": matched,
        "AverageDelayMs": average,
    })

# Save per-run summary
with open(os.path.join(BASE, "per_run_summary.csv"), "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=run_results[0].keys())
    writer.writeheader()
    writer.writerows(run_results)

# Aggregate statistics
run_averages = [
    r["AverageDelayMs"]
    for r in run_results
    if r["AverageDelayMs"] is not None
]

print("\n========== 30-RUN UMAPE RESULTS ==========")

print("Number of runs:", len(run_results))
print("Total messages sent:", total_sent)
print("Total messages received:", total_received)
print("Payload matches:", total_matched)

print(f"Overall PDR: {100 * total_received / total_sent:.2f}%")
print(f"Payload integrity: {100 * total_matched / total_received:.2f}%")

print("\n========== DELAY STATISTICS ==========")

print(f"Mean message delay: {statistics.mean(message_delays):.4f} ms")
print(f"Mean run-average delay: {statistics.mean(run_averages):.4f} ms")
print(f"Run-average standard deviation: {statistics.stdev(run_averages):.4f} ms")
print(f"Minimum run-average delay: {min(run_averages):.4f} ms")
print(f"Maximum run-average delay: {max(run_averages):.4f} ms")
print(f"Median run-average delay: {statistics.median(run_averages):.4f} ms")

print("\nSaved: per_run_summary.csv")
