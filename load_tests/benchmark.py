from __future__ import annotations

import argparse
import asyncio
import json
import random
import statistics
import time
from pathlib import Path

import httpx


async def one_request(client: httpx.AsyncClient, categories: list[str]) -> dict[str, float | int | str]:
    category = random.choice(categories)
    start = time.perf_counter()
    try:
        response = await client.get(f"/api/items/search?category={category}&limit=20")
        elapsed_ms = (time.perf_counter() - start) * 1000
        payload = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
        return {
            "elapsed_ms": elapsed_ms,
            "status_code": response.status_code,
            "server_duration_ms": float(payload.get("duration_ms", elapsed_ms)),
            "error": "" if response.status_code < 400 else f"HTTP {response.status_code}",
        }
    except Exception as exc:  # Keep the benchmark reproducible even when baseline overloads.
        elapsed_ms = (time.perf_counter() - start) * 1000
        return {
            "elapsed_ms": elapsed_ms,
            "status_code": 0,
            "server_duration_ms": elapsed_ms,
            "error": exc.__class__.__name__,
        }


async def run(base_url: str, requests: int, concurrency: int) -> dict[str, float | int]:
    categories = [f"cat-{i}" for i in range(1, 11)]
    limits = httpx.Limits(max_connections=concurrency, max_keepalive_connections=concurrency)
    timeout = httpx.Timeout(60.0)
    results = []
    start = time.perf_counter()
    sem = asyncio.Semaphore(concurrency)

    async with httpx.AsyncClient(base_url=base_url, limits=limits, timeout=timeout) as client:
        async def bounded() -> None:
            async with sem:
                results.append(await one_request(client, categories))

        await asyncio.gather(*(bounded() for _ in range(requests)))

    total_seconds = time.perf_counter() - start
    successful = [item for item in results if int(item["status_code"]) and int(item["status_code"]) < 400]
    latencies = [float(item["elapsed_ms"]) for item in successful] or [0.0]
    server_latencies = [float(item["server_duration_ms"]) for item in successful] or [0.0]
    errors = [item for item in results if item.get("error")]
    return {
        "requests": len(results),
        "concurrency": concurrency,
        "total_seconds": round(total_seconds, 3),
        "throughput_rps": round(len(results) / total_seconds, 2),
        "avg_ms": round(statistics.mean(latencies), 2),
        "p50_ms": round(statistics.median(latencies), 2),
        "p95_ms": round(statistics.quantiles(latencies, n=20)[18], 2),
        "max_ms": round(max(latencies), 2),
        "avg_server_duration_ms": round(statistics.mean(server_latencies), 2),
        "successful_requests": len(successful),
        "errors": len(errors),
        "error_types": sorted({str(item.get("error")) for item in errors}),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--requests", type=int, default=120)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    summary = asyncio.run(run(args.base_url, args.requests, args.concurrency))
    print(json.dumps(summary, indent=2))
    if args.output:
        args.output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
