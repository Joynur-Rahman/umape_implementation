import csv
import json
import os
import statistics

RUNS_DIR = "ns3_integration/results/primitive_runs"
OUTPUT_DIR = "ns3_integration/results"

all_runs = {}

for i in range(1, 6):
    path = os.path.join(RUNS_DIR, f"run_{i}.json")

    with open(path, "r") as f:
        data = json.load(f)

    for result in data["results"]:
        operation = result["operation"]

        all_runs.setdefault(operation, []).append({
            "run": i,
            "mean_ms": result["mean_ms"],
            "median_ms": result["median_ms"],
            "std_dev_ms": result["std_dev_ms"],
        })

summary = []

for operation, runs in all_runs.items():
    means = [r["mean_ms"] for r in runs]

    summary.append({
        "operation": operation,
        "number_of_runs": len(means),
        "iterations_per_run": 1000,
        "average_mean_ms": statistics.mean(means),
        "std_dev_across_runs_ms": statistics.stdev(means),
        "minimum_run_mean_ms": min(means),
        "maximum_run_mean_ms": max(means),
    })

csv_path = os.path.join(OUTPUT_DIR, "primitive_benchmark_summary.csv")
json_path = os.path.join(OUTPUT_DIR, "primitive_benchmark_summary.json")

with open(csv_path, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=summary[0].keys())
    writer.writeheader()
    writer.writerows(summary)

with open(json_path, "w") as f:
    json.dump(summary, f, indent=4)

print("\n========== FIVE-RUN PRIMITIVE BENCHMARK SUMMARY ==========\n")

for result in summary:
    print(result["operation"])
    print(f"  Average:       {result['average_mean_ms']:.6f} ms")
    print(f"  Run SD:        {result['std_dev_across_runs_ms']:.6f} ms")
    print(f"  Minimum mean:  {result['minimum_run_mean_ms']:.6f} ms")
    print(f"  Maximum mean:  {result['maximum_run_mean_ms']:.6f} ms")
    print()

print("Files generated:")
print(csv_path)
print(json_path)
