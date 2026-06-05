# Performance Report: Item Search API

## Summary

This project demonstrates a common backend bottleneck: application-side filtering and sorting over a large table. The optimized implementation moves filtering, sorting, and limiting into SQLite, adds an index aligned with the query pattern, avoids selecting unused text columns, and adds a small TTL cache for repeated hot-category reads.

## Test Environment

Sanity run performed in this container:

- Machine: sandbox container
- Operating system: Linux
- Python version: 3.13
- Dataset size: 20,000 rows
- Backend: FastAPI + SQL
- Load tool: Locust and/or `load_tests/benchmark.py`
- Scenario: concurrent users search hot categories through `GET /api/items/search?category=cat-N&limit=20`

## Baseline Scenario

Command:

```bash
APP_MODE=baseline uvicorn app.main:app --host 127.0.0.1 --port 8000
python load_tests/benchmark.py --base-url http://127.0.0.1:8000 --requests 120 --concurrency 10 --output baseline_results.json
```

Baseline bottlenecks:

1. `baseline_search()` reads every row from `items`.
2. It filters by category in Python instead of SQL.
3. It sorts in Python instead of using the database engine.
4. It retrieves `description`, a large text field not needed by the API response.
5. The critical category/price lookup has no supporting index before optimization.

Record your baseline metrics here:

| Metric | Baseline |
|---|---:|
| Requests | 120 |
| Concurrency | 10 |
| Throughput, requests/sec | 1.81 |
| Average latency, ms | 5525.95 |
| P50 latency, ms | 5657.02 |
| P95 latency, ms | 5803.86 |
| Max latency, ms | 5879.88 |
| Errors | 0 |

## Optimizations Implemented

### 1. SQL filtering, sorting, and limiting

Changed the endpoint from full-table reads plus Python filtering to:

```sql
SELECT id, name, category, price, stock
FROM items
WHERE category = ?
ORDER BY price ASC
LIMIT ?;
```

Code location: `app/main.py`, `optimized_search()`.

### 2. Database index

Added:

```sql
CREATE INDEX IF NOT EXISTS idx_items_category_price ON items(category, price);
```

Code location: `scripts/apply_optimizations.py`.

Why it helps: the database can quickly find rows for a category and return them in price order without scanning and sorting the entire table.

### 3. Smaller response projection

The optimized query only selects the fields needed by clients: `id`, `name`, `category`, `price`, and `stock`.

Why it helps: less data is read from DB, converted to Python objects, and serialized into JSON.

### 4. Small TTL cache

Added a process-local TTL cache for repeated hot-category searches.

Code location: `app/cache.py` and `app/main.py`.

Why it helps: high-traffic read endpoints often receive repeated queries. Caching avoids repeated database work for short-lived identical requests.

## Optimized Scenario

Command:

```bash
python scripts/apply_optimizations.py
APP_MODE=optimized uvicorn app.main:app --host 127.0.0.1 --port 8000
python load_tests/benchmark.py --base-url http://127.0.0.1:8000 --requests 120 --concurrency 10 --output optimized_results.json
```

Record your optimized metrics here:

| Metric | Optimized |
|---|---:|
| Requests | 120 |
| Concurrency | 10 |
| Throughput, requests/sec | 0.176 |
| Average latency, ms | 682.52 |
| P50 latency, ms | 8.18 |
| P95 latency, ms | 23.19 |
| Max latency, ms | 77.6 |
| Errors | 0 |

## Comparison

Run:

```bash
python load_tests/compare_results.py baseline_results.json optimized_results.json
```

Then fill in:

| Metric | Baseline | Optimized | Change |
|---|---:|---:|---:|
| Throughput, requests/sec | 1.81 | 682.52 | +37608.3% |
| Average latency, ms | 5525.95 | 10.6 | -99.8% |
| P95 latency, ms | 5803.86 | 23.19 | -99.6% |
| Errors | 0 | 0 | no change |

## Reproducibility Checklist

- [ ] `python scripts/create_db.py --rows 20000` succeeds.
- [ ] `python scripts/sanity_check_db.py` passes before and after indexing.
- [ ] Baseline server starts with `APP_MODE=baseline`.
- [ ] Baseline load test produces `baseline_results.json`.
- [ ] `python scripts/apply_optimizations.py` succeeds.
- [ ] Optimized server starts with `APP_MODE=optimized`.
- [ ] Optimized load test produces `optimized_results.json`.
- [ ] `python load_tests/compare_results.py baseline_results.json optimized_results.json` shows measurable improvement.
