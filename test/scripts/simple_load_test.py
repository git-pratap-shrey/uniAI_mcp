#!/usr/bin/env python3
"""
Simplified Load Test for uniAI-MCP

This version tests concurrent performance by directly calling the Python functions
instead of going through HTTP/MCP protocol. This allows us to test the core
concurrency performance without protocol complexities.
"""

import argparse
import asyncio
import json
import os
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Add project root to path for imports
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

# Import the actual functions we want to test
from uniai_mcp.main import get_availability, get_syllabus, get_notes, get_pyq
from uniai_mcp.utils import get_journal_mode, set_journal_mode, enable_wal_mode, enable_rollback_mode


@dataclass
class RequestStats:
    """Stats for a single request."""
    success: bool = False
    latency_ms: float = 0.0
    error: str | None = None


@dataclass
class LoadTestResult:
    """Aggregated results from a load test."""
    total_requests: int
    successful_requests: int
    failed_requests: int
    error_rate: float
    throughput_rps: float
    latency_min_ms: float
    latency_p50_ms: float
    latency_p90_ms: float
    latency_p95_ms: float
    latency_p99_ms: float
    latency_max_ms: float
    tool_calls: dict[str, int] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "error_rate": self.error_rate,
            "throughput_rps": self.throughput_rps,
            "latency_ms": {
                "min": self.latency_min_ms,
                "p50": self.latency_p50_ms,
                "p90": self.latency_p90_ms,
                "p95": self.latency_p95_ms,
                "p99": self.latency_p99_ms,
                "max": self.latency_max_ms,
            },
            "tool_calls": self.tool_calls,
        }
    
    def to_markdown(self) -> str:
        """Generate a markdown summary table."""
        return f"""
## Load Test Results

| Metric | Value |
|--------|-------|
| Total Requests | {self.total_requests} |
| Successful | {self.successful_requests} |
| Failed | {self.failed_requests} |
| Error Rate | {self.error_rate:.2f}% |
| Throughput | {self.throughput_rps:.2f} RPS |
| Latency Min | {self.latency_min_ms:.2f} ms |
| Latency p50 | {self.latency_p50_ms:.2f} ms |
| Latency p90 | {self.latency_p90_ms:.2f} ms |
| Latency p95 | {self.latency_p95_ms:.2f} ms |
| Latency p99 | {self.latency_p99_ms:.2f} ms |
| Latency Max | {self.latency_max_ms:.2f} ms |

### Tool Call Distribution
| Tool | Calls |
|------|-------|
""" + "\n".join(
            f"| {tool} | {count} |" for tool, count in self.tool_calls.items()
        )


def get_test_requests(scenario: str) -> list[tuple[callable, tuple]]:
    """Generate test request callables based on scenario."""
    requests = []
    
    if scenario == "availability":
        # Only availability calls
        requests = [(get_availability, ())]
        
    elif scenario == "syllabus":
        # Syllabus calls for all available subjects
        subject_codes = ["BCS501H", "BCS502IH", "BCS503H", "BCS054H", "BCS055H"]
        requests = [(get_syllabus, (code,)) for code in subject_codes]
        
    elif scenario == "notes":
        # Notes calls for units 1-5 of a subject
        subject_codes = ["BCS501H", "BCS502IH", "BCS503H", "BCS054H", "BCS055H"]
        requests = [(get_notes, (code, unit)) for code in subject_codes for unit in range(1, 6)]
        
    elif scenario == "pyq":
        # PYQ calls for all available subjects
        subject_codes = ["BCS501H", "BCS502IH", "BCS503H", "BCS054H", "BCS055H"]
        requests = [(get_pyq, (code,)) for code in subject_codes]
        
    elif scenario == "mixed":
        # Realistic mixed distribution: 20% availability, 30% syllabus, 35% notes, 15% pyq
        subject_codes = ["BCS501H", "BCS502IH", "BCS503H", "BCS054H", "BCS055H"]
        
        # Availability (20%)
        availability_requests = [(get_availability, ()) for _ in range(2)]
        
        # Syllabus (30%)
        syllabus_requests = [(get_syllabus, (code,)) for code in subject_codes[:3]]
        
        # Notes (35%)
        notes_requests = [(get_notes, (code, 1)) for code in subject_codes[:4]]
        
        # PYQ (15%)
        pyq_requests = [(get_pyq, (code,)) for code in subject_codes[:2]]
        
        requests = availability_requests + syllabus_requests + notes_requests + pyq_requests
        
    else:
        raise ValueError(f"Unknown scenario: {scenario}")
    
    return requests


def count_tool_calls(requests: list[tuple[callable, tuple]]) -> dict[str, int]:
    """Count tool calls in requests."""
    counts = defaultdict(int)
    for func, _ in requests:
        func_name = func.__name__
        counts[func_name] += 1
    return dict(counts)


async def call_function(func: callable, args: tuple) -> RequestStats:
    """Call a function and record latency."""
    start_time = time.perf_counter()
    
    try:
        result = func(*args)
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        
        # Check if the result indicates an error
        if isinstance(result, str) and result.startswith("ERROR:"):
            return RequestStats(
                success=False,
                latency_ms=elapsed_ms,
                error=result[:100],  # Truncate error message
            )
        
        return RequestStats(success=True, latency_ms=elapsed_ms)
        
    except Exception as e:
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        return RequestStats(
            success=False,
            latency_ms=elapsed_ms,
            error=str(e)[:100],  # Truncate error message
        )


async def run_load_test(
    concurrency: int,
    requests_per_worker: int,
    scenario: str,
    warmup: int = 10,
) -> LoadTestResult:
    """Run a load test with specified parameters."""
    # Get test requests for scenario
    test_requests = get_test_requests(scenario)
    total_requests = len(test_requests) * requests_per_worker
    
    # Count tools in test requests (per iteration)
    tool_calls_per_iteration = count_tool_calls(test_requests)
    
    # Warmup phase
    if warmup > 0:
        for _ in range(min(warmup, len(test_requests))):
            func, args = test_requests[_ % len(test_requests)]
            await call_function(func, args)
    
    # Main test phase
    semaphore = asyncio.Semaphore(concurrency)
    stats: list[RequestStats] = []
    
    async def bounded_call(index: int):
        async with semaphore:
            func, args = test_requests[index % len(test_requests)]
            return await call_function(func, args)
    
    start_time = time.perf_counter()
    tasks = [bounded_call(i) for i in range(total_requests)]
    results = await asyncio.gather(*tasks)
    elapsed_time = time.perf_counter() - start_time
    
    # Collect statistics
    stats = list(results)
    successful = sum(1 for s in stats if s.success)
    failed = total_requests - successful
    
    latencies = [s.latency_ms for s in stats if s.success]
    latencies.sort()
    
    # Calculate percentiles
    n = len(latencies)
    if n == 0:
        return LoadTestResult(
            total_requests=total_requests,
            successful_requests=0,
            failed_requests=total_requests,
            error_rate=100.0,
            throughput_rps=0.0,
            latency_min_ms=0.0,
            latency_p50_ms=0.0,
            latency_p90_ms=0.0,
            latency_p95_ms=0.0,
            latency_p99_ms=0.0,
            latency_max_ms=0.0,
            tool_calls=tool_calls_per_iteration,
        )
    
    def percentile(p: float) -> float:
        idx = int(p / 100.0 * n)
        idx = min(idx, n - 1)
        return latencies[idx]
    
    error_rate = (failed / total_requests) * 100 if total_requests > 0 else 0
    throughput = total_requests / elapsed_time if elapsed_time > 0 else 0
    
    return LoadTestResult(
        total_requests=total_requests,
        successful_requests=successful,
        failed_requests=failed,
        error_rate=error_rate,
        throughput_rps=throughput,
        latency_min_ms=min(latencies),
        latency_p50_ms=percentile(50),
        latency_p90_ms=percentile(90),
        latency_p95_ms=percentile(95),
        latency_p99_ms=percentile(99),
        latency_max_ms=max(latencies),
        tool_calls=tool_calls_per_iteration,
    )


def print_results(result: LoadTestResult, json_output: bool = False):
    """Print or return results in requested format."""
    if json_output:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        print(result.to_markdown())


async def main():
    parser = argparse.ArgumentParser(
        description="Simplified load generator for uniAI-MCP (direct function calls)"
    )
    parser.add_argument(
        "--concurrency",
        "-c",
        type=int,
        default=5,
        help="Number of parallel worker tasks (default: 5)",
    )
    parser.add_argument(
        "--requests",
        "-n",
        type=int,
        default=100,
        help="Total number of requests per scenario (default: 100)",
    )
    parser.add_argument(
        "--scenario",
        "-s",
        choices=["availability", "syllabus", "notes", "pyq", "mixed"],
        default="mixed",
        help="Test scenario (default: mixed)",
    )
    parser.add_argument(
        "--warmup",
        "-w",
        type=int,
        default=10,
        help="Number of warmup requests (default: 10)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output raw JSON metrics",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Output file path for results (default: stdout)",
    )
    
    args = parser.parse_args()
    
    # Run load test
    result = await run_load_test(
        concurrency=args.concurrency,
        requests_per_worker=args.requests,
        scenario=args.scenario,
        warmup=args.warmup,
    )
    
    # Print or save results
    if args.output:
        with open(args.output, "w") as f:
            f.write(result.to_markdown())
        print(f"Results saved to {args.output}")
    else:
        print_results(result, json_output=args.json)


if __name__ == "__main__":
    asyncio.run(main())
