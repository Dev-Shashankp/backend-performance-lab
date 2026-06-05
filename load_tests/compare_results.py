from __future__ import annotations

import json
import sys
from pathlib import Path


def pct_change(old: float, new: float) -> float:
    if old == 0:
        return 0.0
    return ((new - old) / old) * 100


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python load_tests/compare_results.py baseline_results.json optimized_results.json")
    baseline = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    optimized = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))

    print("# Load Test Comparison")
    print(f"Throughput: {baseline['throughput_rps']} rps -> {optimized['throughput_rps']} rps ({pct_change(baseline['throughput_rps'], optimized['throughput_rps']):+.1f}%)")
    print(f"Average latency: {baseline['avg_ms']} ms -> {optimized['avg_ms']} ms ({pct_change(baseline['avg_ms'], optimized['avg_ms']):+.1f}%)")
    print(f"P95 latency: {baseline['p95_ms']} ms -> {optimized['p95_ms']} ms ({pct_change(baseline['p95_ms'], optimized['p95_ms']):+.1f}%)")
    print(f"Errors: {baseline['errors']} -> {optimized['errors']}")


if __name__ == "__main__":
    main()
