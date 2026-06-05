# Backend Performance Bottleneck Lab

A local, free/open-source backend performance project that demonstrates how to find and fix a bottleneck in a CRUD-style API.

## What is included

- FastAPI backend with SQL database
- Baseline mode with intentionally inefficient search logic
- Optimized mode using SQL filtering, indexing, smaller projections, and a small TTL cache
- Locust load test script
- Python benchmark script for quick local comparison
- Pytest sanity checks
- Performance report in `docs/performance_report.md`

## Requirements

- Python 3.10+
- SQL

## Setup

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Step 1: Create the local database

```bash
python scripts/create_db.py --rows 20000
```

Sanity check:

```bash
python scripts/sanity_check_db.py
```

## Step 2: Run the backend in baseline mode

```bash
APP_MODE=baseline uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open another terminal and check:

```bash
curl "http://127.0.0.1:8000/health"
curl "http://127.0.0.1:8000/api/items/search?category=cat-10&limit=20"
```

## Step 3: Run the baseline load test

Option A, quick benchmark:

```bash
python load_tests/benchmark.py --base-url http://127.0.0.1:8000 --requests 120 --concurrency 10 --output baseline_results.json
```

Option B, Locust:

```bash
locust -f load_tests/locustfile.py --host http://127.0.0.1:8000 --headless -u 50 -r 10 -t 60s --csv baseline
```

## Step 4: Apply optimizations

Stop the baseline server, then run:

```bash
python scripts/apply_optimizations.py
```

Sanity check:

```bash
python scripts/sanity_check_db.py
```

## Step 5: Run the optimized backend

```bash
APP_MODE=optimized uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Run the same load scenario:

```bash
python load_tests/benchmark.py --base-url http://127.0.0.1:8000 --requests 120 --concurrency 10 --output optimized_results.json
```

Or with Locust:

```bash
locust -f load_tests/locustfile.py --host http://127.0.0.1:8000 --headless -u 50 -r 10 -t 60s --csv optimized
```

## Step 6: Compare results

```bash
python load_tests/compare_results.py baseline_results.json optimized_results.json
```

Machine's measured baseline and optimized metrics are in `docs/performance_report.md`