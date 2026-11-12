"""
Tests for load test utilities and CLI.
"""

import json
import sys
import pytest
from pathlib import Path

from uniai_mcp.utils import (
    get_journal_mode,
    set_journal_mode,
    enable_wal_mode,
    enable_rollback_mode,
)

# Skip WAL tests if SQLite doesn't support it
try:
    _ = get_journal_mode()
    WAL_SUPPORTED = True
except Exception:
    WAL_SUPPORTED = False


@pytest.mark.skipif(not WAL_SUPPORTED, reason="SQLite WAL mode not supported")
class TestJournalMode:
    """Tests for journal mode functions."""

    def test_get_journal_mode_returns_valid_mode(self):
        """get_journal_mode should return a valid SQLite journal mode."""
        mode = get_journal_mode()
        valid_modes = ["delete", "truncate", "persist", "memory", "wal", "off"]
        assert mode.lower() in valid_modes

    def test_set_journal_mode_switches_mode(self):
        """set_journal_mode should switch to the requested mode."""
        # Save original mode
        original = get_journal_mode()

        try:
            # Switch to WAL
            previous = set_journal_mode("WAL")
            assert previous.lower() == original.lower()
            assert get_journal_mode().lower() == "wal"

            # Switch back to rollback
            previous = set_journal_mode("DELETE")
            assert previous.lower() == "wal"
            assert get_journal_mode().lower() == "delete"
        finally:
            # Restore original mode
            set_journal_mode(original)

    def test_enable_wal_mode(self):
        """enable_wal_mode should switch to WAL mode."""
        original = get_journal_mode()

        try:
            previous = enable_wal_mode()
            assert get_journal_mode().lower() == "wal"
            # Should return the previous mode (case-insensitive comparison)
            assert previous.lower() == original.lower()
        finally:
            enable_rollback_mode()  # Always restore

    def test_enable_rollback_mode(self):
        """enable_rollback_mode should switch to DELETE (rollback) mode."""
        original = get_journal_mode()

        try:
            # First enable WAL
            enable_wal_mode()
            previous = enable_rollback_mode()
            assert get_journal_mode().lower() == "delete"
            assert previous.lower() == "wal"
        finally:
            # Restore original
            set_journal_mode(original)


class TestLoadTestRequestGeneration:
    """Tests for request generation functions in load_test.py."""

    def test_get_test_requests_availability(self):
        """Test availability scenario generates correct request count."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from load_test import get_test_requests

        requests = get_test_requests("availability", "test-host")
        assert len(requests) == 1
        assert requests[0]["params"]["name"] == "get_availability"

    def test_get_test_requests_syllabus(self):
        """Test syllabus scenario generates requests for available subjects."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from load_test import get_test_requests

        requests = get_test_requests("syllabus", "test-host")
        # Should have requests for multiple subjects
        assert len(requests) >= 1
        assert all(r["params"]["name"] == "get_syllabus" for r in requests)

    def test_get_test_requests_notes(self):
        """Test notes scenario generates requests for all units."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from load_test import get_test_requests

        requests = get_test_requests("notes", "test-host")
        # Should have 5 units per subject
        assert len(requests) >= 5
        assert all(r["params"]["name"] == "get_notes" for r in requests)

    def test_get_test_requests_pyq(self):
        """Test PYQ scenario generates requests for available subjects."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from load_test import get_test_requests

        requests = get_test_requests("pyq", "test-host")
        # Should have requests for multiple subjects
        assert len(requests) >= 1
        assert all(r["params"]["name"] == "get_pyq" for r in requests)

    def test_get_test_requests_mixed_distribution(self):
        """Test mixed scenario generates requests with expected distribution."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from load_test import get_test_requests

        requests = get_test_requests("mixed", "test-host")
        assert len(requests) >= 1

        # Count by tool
        tool_counts = {}
        for req in requests:
            tool = req["params"]["name"]
            tool_counts[tool] = tool_counts.get(tool, 0) + 1

        # Mixed should include all tool types
        assert "get_availability" in tool_counts
        assert "get_syllabus" in tool_counts
        assert "get_notes" in tool_counts
        assert "get_pyq" in tool_counts

    def test_get_test_requests_invalid_scenario(self):
        """Test that invalid scenario raises ValueError."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from load_test import get_test_requests

        with pytest.raises(ValueError):
            get_test_requests("invalid_scenario", "test-host")


class TestLoadTestResult:
    """Tests for LoadTestResult dataclass."""

    def test_to_dict_structure(self):
        """Test to_dict produces correct structure."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from load_test import LoadTestResult

        result = LoadTestResult(
            total_requests=100,
            successful_requests=95,
            failed_requests=5,
            error_rate=5.0,
            throughput_rps=100.0,
            latency_min_ms=10.0,
            latency_p50_ms=20.0,
            latency_p90_ms=30.0,
            latency_p95_ms=35.0,
            latency_p99_ms=40.0,
            latency_max_ms=100.0,
            tool_calls={"get_availability": 20, "get_syllabus": 30},
        )

        data = result.to_dict()
        assert data["total_requests"] == 100
        assert data["successful_requests"] == 95
        assert data["failed_requests"] == 5
        assert data["error_rate"] == 5.0
        assert data["throughput_rps"] == 100.0
        assert "latency_ms" in data
        assert data["latency_ms"]["p50"] == 20.0
        assert data["tool_calls"]["get_availability"] == 20

    def test_to_markdown_table(self):
        """Test to_markdown produces markdown table format."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from load_test import LoadTestResult

        result = LoadTestResult(
            total_requests=100,
            successful_requests=95,
            failed_requests=5,
            error_rate=5.0,
            throughput_rps=100.0,
            latency_min_ms=10.0,
            latency_p50_ms=20.0,
            latency_p90_ms=30.0,
            latency_p95_ms=35.0,
            latency_p99_ms=40.0,
            latency_max_ms=100.0,
            tool_calls={"get_availability": 20},
        )

        markdown = result.to_markdown()
        assert "# Load Test Results" in markdown
        assert "Metric | Value" in markdown
        assert "| 100 |" in markdown  # Total requests
        assert "| get_availability | 20 |" in markdown  # Tool calls


class TestCountToolCalls:
    """Tests for count_tool_calls function."""

    def test_count_single_tool(self):
        """Test counting when all requests use same tool."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from load_test import count_tool_calls

        requests = [
            {"params": {"name": "get_availability"}},
            {"params": {"name": "get_availability"}},
            {"params": {"name": "get_availability"}},
        ]

        counts = count_tool_calls(requests)
        assert counts["get_availability"] == 3

    def test_count_multiple_tools(self):
        """Test counting when requests use multiple tools."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        from load_test import count_tool_calls

        requests = [
            {"params": {"name": "get_availability"}},
            {"params": {"name": "get_syllabus"}},
            {"params": {"name": "get_availability"}},
            {"params": {"name": "get_notes"}},
            {"params": {"name": "get_syllabus"}},
        ]

        counts = count_tool_calls(requests)
        assert counts["get_availability"] == 2
        assert counts["get_syllabus"] == 2
        assert counts["get_notes"] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
