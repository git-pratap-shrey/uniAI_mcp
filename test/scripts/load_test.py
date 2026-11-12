#!/usr/bin/env python3
"""
Async Load Generator for uniAI-MCP

A standalone asynchronous load testing client that sends concurrent requests
to the uniAI-MCP server and reports performance metrics.

Usage:
    uv run python scripts/load_test.py --concurrency 5 --requests 100 --scenario mixed
"""

import argparse
import asyncio
import json
import os
import sys
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

# Add project root to path for imports
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

# Server URL
DEFAULT_URL = "http://127.0.0.1:3001"
DEFAULT_HOST_HEADER = "uniai-mcp.git-pratap-shrey.online"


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


def get_test_requests(scenario: str, host_header: str) -> list[dict[str, Any]]:
    """Generate test request payloads based on scenario."""
    requests = []
    
    if scenario == "availability":
        # Only availability calls
        requests = [{
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "get_availability"}
        }]
        
    elif scenario == "syllabus":
        # Syllabus calls for all available subjects
        subject_codes = ["BCS501H", "BCS502IH", "BCS503H", "BCS054H", "BCS055H"]
        requests = [{
            "jsonrpc": "2.0",
            "id": i + 1,
            "method": "tools/call",
            "params": {"name": "get_syllabus", "arguments": {"code": code}}
        } for i, code in enumerate(subject_codes)]
        
    elif scenario == "notes":
        # Notes calls for units 1-5 of a subject
        subject_codes = ["BCS501H", "BCS502IH", "BCS503H", "BCS054H", "BCS055H"]
        requests = [{
            "jsonrpc": "2.0",
            "id": i + 1,
            "method": "tools/call",
            "params": {"name": "get_notes", "arguments": {"code": code, "unit": unit}}
        } for i, (code, unit) in enumerate(
            [(code, unit) for code in subject_codes for unit in range(1, 6)]
        )]
        
    elif scenario == "pyq":
        # PYQ calls for all available subjects
        subject_codes = ["BCS501H", "BCS502IH", "BCS503H", "BCS054H", "BCS055H"]
        requests = [{
            "jsonrpc": "2.0",
            "id": i + 1,
            "method": "tools/call",
            "params": {"name": "get_pyq", "arguments": {"code": code}}
        } for i, code in enumerate(subject_codes)]
        
    elif scenario == "mixed":
        # Realistic mixed distribution: 20% availability, 30% syllabus, 35% notes, 15% pyq
        subject_codes = ["BCS501H", "BCS502IH", "BCS503H", "BCS054H", "BCS055H"]
        
        # Availability (20%)
        availability_requests = [{
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "get_availability"}
        }]
        
        # Syllabus (30%)
        syllabus_requests = [{
            "jsonrpc": "2.0",
            "id": i + 2,
            "method": "tools/call",
            "params": {"name": "get_syllabus", "arguments": {"code": code}}
        } for i, code in enumerate(subject_codes[:3])]
        
        # Notes (35%)
        notes_requests = [{
            "jsonrpc": "2.0",
            "id": i + 5,
            "method": "tools/call",
            "params": {"name": "get_notes", "arguments": {"code": code, "unit": 1}}
        } for i, code in enumerate(subject_codes[:4])]
        
        # PYQ (15%)
        pyq_requests = [{
            "jsonrpc": "2.0",
            "id": i + 9,
            "method": "tools/call",
            "params": {"name": "get_pyq", "arguments": {"code": code}}
        } for i, code in enumerate(subject_codes[:2])]
        
        requests = availability_requests + syllabus_requests + notes_requests + pyq_requests
        
    else:
        raise ValueError(f"Unknown scenario: {scenario}")
    
    return requests


def count_tool_calls(requests: list[dict[str, Any]]) -> dict[str, int]:
    """Count tool calls in requests."""
    counts = defaultdict(int)
    for req in requests:
        tool_name = req["params"].get("name", "unknown")
        counts[tool_name] += 1
    return dict(counts)


def parse_sse_response(text: str) -> dict | None:
    """Parse Server-Sent Events response."""
    lines = text.strip().split('\n')
    for line in lines:
        if line.startswith('data: '):
            data_line = line[6:]  # Remove 'data: ' prefix
            try:
                return json.loads(data_line)
            except json.JSONDecodeError:
                continue
    return None


async def create_mcp_session(
    client: httpx.AsyncClient,
    host_header: str,
) -> str | None:
    """Create an MCP session and return session ID."""
    headers = {
        "Host": host_header, 
        "Content-Type": "application/json",
        "Accept": "text/event-stream, application/json"
    }
    
    # Initialize session request
    init_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "clientInfo": {
                "name": "uniAI-load-test",
                "version": "1.0.0"
            },
            "capabilities": {}
        }
    }
    
    try:
        response = await client.post("/mcp", json=init_request, headers=headers, timeout=10.0)
        
        if response.status_code == 200:
            # Parse SSE response
            data = parse_sse_response(response.text)
            if data and "result" in data:
                # For MCP streamable HTTP, the session is maintained via the HTTP connection
                # We need to keep the connection open. For load testing, we'll just use the base URL
                return ""  # Empty string indicates use base URL without session ID
        
        print(f"Failed to create session: {response.status_code} {response.text}")
        return None
        
    except Exception as e:
        print(f"Session creation error: {e}")
        return None


async def send_request(
    client: httpx.AsyncClient,
    request: dict[str, Any],
    host_header: str,
    session_id: str,
) -> RequestStats:
    """Send a single MCP request and record latency."""
    headers = {
        "Host": host_header, 
        "Content-Type": "application/json",
        "Accept": "text/event-stream, application/json"
    }
    
    start_time = time.perf_counter()
    
    try:
        # Determine endpoint based on session_id
        endpoint = "/mcp" if session_id == "" else f"/mcp/{session_id}"
        
        # Send request
        response = await client.post(
            endpoint,
            json=request,
            headers=headers,
            timeout=30.0,
        )
        
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        
        if response.status_code == 200:
            # Parse SSE response if needed
            data = parse_sse_response(response.text)
            if not data:
                # Try to parse as regular JSON
                try:
                    data = response.json()
                except:
                    data = {}
            
            if "error" in data:
                return RequestStats(
                    success=False,
                    latency_ms=elapsed_ms,
                    error=f"MCP error: {data['error'].get('message', 'Unknown')}",
                )
            return RequestStats(success=True, latency_ms=elapsed_ms)
        else:
            return RequestStats(
                success=False,
                latency_ms=elapsed_ms,
                error=f"HTTP {response.status_code}",
            )
            
    except httpx.TimeoutException:
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        return RequestStats(
            success=False,
            latency_ms=elapsed_ms,
            error="Timeout",
        )
    except httpx.RequestError as e:
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        return RequestStats(
            success=False,
            latency_ms=elapsed_ms,
            error=str(e),
        )


async def run_load_test(
    url: str,
    host_header: str,
    concurrency: int,
    requests_per_worker: int,
    scenario: str,
    warmup: int = 10,
) -> LoadTestResult:
    """Run a load test with specified parameters."""
    # Get test requests for scenario
    test_requests = get_test_requests(scenario, host_header)
    total_requests = len(test_requests) * requests_per_worker
    
    # Count tools in test requests (per iteration)
    tool_calls_per_iteration = count_tool_calls(test_requests)
    
    # Create MCP session
    async with httpx.AsyncClient(base_url=url, timeout=30.0) as client:
        session_id = await create_mcp_session(client, host_header)
        if not session_id:
            print(f"Failed to create MCP session")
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
        
        print(f"Created MCP session: {session_id}")
        
        # Warmup phase
        if warmup > 0:
            for _ in range(min(warmup, len(test_requests))):
                req = test_requests[_ % len(test_requests)]
                await send_request(client, req, host_header, session_id)
        
        # Main test phase
        semaphore = asyncio.Semaphore(concurrency)
        stats: list[RequestStats] = []
        
        async def bounded_send(index: int):
            async with semaphore:
                async with httpx.AsyncClient(base_url=url, timeout=30.0) as worker_client:
                    req = test_requests[index % len(test_requests)]
                    return await send_request(worker_client, req, host_header, session_id)
        
        start_time = time.perf_counter()
        tasks = [bounded_send(i) for i in range(total_requests)]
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
        description="Async load generator for uniAI-MCP"
    )
    parser.add_argument(
        "--url",
        "-u",
        default=DEFAULT_URL,
        help=f"MCP endpoint URL (default: {DEFAULT_URL})",
    )
    parser.add_argument(
        "--host-header",
        "-H",
        default=DEFAULT_HOST_HEADER,
        help=f"Host header for DNS rebinding check (default: {DEFAULT_HOST_HEADER})",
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
        url=args.url,
        host_header=args.host_header,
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
