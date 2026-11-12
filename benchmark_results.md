# uniAI-MCP Load Test Results

**Generated:** 2026-10-20 19:19:02

# uniAI-MCP Load Test Results

**Generated:** 2026-10-20 19:19:02

## Overview

This benchmark suite evaluates the concurrent performance, latency, and scalability 
of the uniAI-MCP server.

## Configuration

- **Server:** uniAI-MCP (streamable HTTP on port 3001)
- **Database:** SQLite (/home/anon/PROJECTS/uniAI-MCP/database.db)
- **Host Header:** uniai-mcp.git-pratap-shrey.online

## Test Parameters

| Tier | Concurrency | Requests | Description |
|------|-------------|----------|-------------|
| 5 | 100 | Baseline |
| 10 | 250 | Moderate |
| 25 | 500 | High |
| 50 | 1000 | Saturation |
| 100 | 1000 | Overload |

## Scenarios

| Scenario | Description |
|----------|-------------|
| availability | Metadata query (1 SQLite query, 0 file reads) |
| syllabus | Single document (1 query + 1 file, 5-35 KB) |
| notes | Unit notes (1 query + 1 file, 5-35 KB) |
| pyq | Heavy aggregation (1 query + 34 files, ~196 KB) |
| mixed | Realistic distribution (20% avail, 30% syllabus, 35% notes, 15% pyq) |

## Test Execution


---

## Results

### Tier 5 Concurrent Requests

| Scenario | Throughput (RPS) | p50 Latency | Error Rate |
|----------|------------------|-------------|------------|
| availability | 7926.24 | 0.11 ms | 0.00% |
| syllabus | 9249.35 | 0.09 ms | 0.00% |
| notes | 9994.06 | 0.15 ms | 80.00% |
| pyq | 4112.37 | 0.73 ms | 80.00% |
| mixed | 5155.90 | 0.13 ms | 36.36% |

### Tier 10 Concurrent Requests

| Scenario | Throughput (RPS) | p50 Latency | Error Rate |
|----------|------------------|-------------|------------|
| availability | 6234.53 | 0.14 ms | 0.00% |
| syllabus | 8625.99 | 0.10 ms | 0.00% |
| notes | 9712.57 | 0.16 ms | 80.00% |
| pyq | 5000.39 | 0.63 ms | 80.00% |
| mixed | 5230.43 | 0.14 ms | 36.36% |

### Tier 25 Concurrent Requests

| Scenario | Throughput (RPS) | p50 Latency | Error Rate |
|----------|------------------|-------------|------------|
| availability | 8528.95 | 0.10 ms | 0.00% |
| syllabus | 9101.47 | 0.09 ms | 0.00% |
| notes | 9872.03 | 0.15 ms | 80.00% |
| pyq | 4898.47 | 0.64 ms | 80.00% |
| mixed | 5831.48 | 0.12 ms | 36.36% |

### Tier 50 Concurrent Requests

| Scenario | Throughput (RPS) | p50 Latency | Error Rate |
|----------|------------------|-------------|------------|
| availability | 8551.40 | 0.10 ms | 0.00% |
| syllabus | 9064.59 | 0.09 ms | 0.00% |
| notes | 10178.55 | 0.14 ms | 80.00% |
| pyq | 4643.94 | 0.65 ms | 80.00% |
| mixed | 5533.80 | 0.13 ms | 36.36% |

### Tier 100 Concurrent Requests

| Scenario | Throughput (RPS) | p50 Latency | Error Rate |
|----------|------------------|-------------|------------|
| availability | 8459.96 | 0.10 ms | 0.00% |
| syllabus | 9502.06 | 0.09 ms | 0.00% |
| notes | 8897.29 | 0.16 ms | 80.00% |
| pyq | 4858.61 | 0.64 ms | 80.00% |
| mixed | 5586.63 | 0.13 ms | 36.36% |

## WAL Mode vs Rollback Journal

Testing with high concurrency (50 concurrent requests):

[0;34m[INFO][0m Running: mixed (concurrency=50, requests=1000, mode=wal)
Results saved to /tmp/tmp.SPHfC6KHlI

## Load Test Results

| Metric | Value |
|--------|-------|
| Total Requests | 11000 |
| Successful | 7000 |
| Failed | 4000 |
| Error Rate | 36.36% |
| Throughput | 2784.09 RPS |
| Latency Min | 0.22 ms |
| Latency p50 | 0.31 ms |
| Latency p90 | 0.88 ms |
| Latency p95 | 0.94 ms |
| Latency p99 | 1.09 ms |
| Latency Max | 2.38 ms |

### Tool Call Distribution
| Tool | Calls |
|------|-------|
| get_availability | 2 |
| get_syllabus | 3 |
| get_notes | 4 |
| get_pyq | 2 |[0;34m[INFO][0m Running: mixed (concurrency=50, requests=1000, mode=rollback)
Results saved to /tmp/tmp.YSgdemejtI

## Load Test Results

| Metric | Value |
|--------|-------|
| Total Requests | 11000 |
| Successful | 7000 |
| Failed | 4000 |
| Error Rate | 36.36% |
| Throughput | 5475.30 RPS |
| Latency Min | 0.09 ms |
| Latency p50 | 0.13 ms |
| Latency p90 | 0.67 ms |
| Latency p95 | 0.72 ms |
| Latency p99 | 0.89 ms |
| Latency Max | 2.49 ms |

### Tool Call Distribution
| Tool | Calls |
|------|-------|
| get_availability | 2 |
| get_syllabus | 3 |
| get_notes | 4 |
| get_pyq | 2 |---

## Summary

Load test completed at 2026-10-20 19:19:48
Results saved to: benchmark_results.md
