#!/bin/bash
#
# Automated Load Test Suite Runner for uniAI-MCP
#
# This script:
# 1. Detects or launches the uniAI-MCP server
# 2. Tests with WAL mode enabled (if supported)
# 3. Runs full benchmark suite across all tiers
# 4. Generates consolidated markdown report
#

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BASE_DIR="${BASE_DIR:-$PROJECT_ROOT}"
DB_PATH="${DB_PATH:-$PROJECT_ROOT/database.db}"
SERVER_PORT=3001
SERVER_URL="http://127.0.0.1:$SERVER_PORT/mcp"
HOST_HEADER="uniai-mcp.git-pratap-shrey.online"
RESULTS_FILE="benchmark_results.md"

# Test tiers (concurrency, requests)
declare -a TIERS=(
    "5:100"    # Tier 1: Baseline
    "10:250"   # Tier 2: Moderate
    "25:500"   # Tier 3: High
    "50:1000"  # Tier 4: Saturation
    "100:1000" # Tier 5: Overload
)

# Scenarios to test
declare -a SCENARIOS=(
    "availability"
    "syllabus"
    "notes"
    "pyq"
    "mixed"
)

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if server is running
is_server_running() {
    curl -s -o /dev/null -w "%{http_code}" "$SERVER_URL" 2>/dev/null | grep -q "200"
}

# Launch server if not running
launch_server() {
    log_info "Server not running. Launching uniAI-MCP server..."
    
    cd "$PROJECT_ROOT"
    uv run -m src.uniai_mcp.main > /tmp/uniai_mcp.log 2>&1 &
    SERVER_PID=$!
    
    log_info "Waiting for server to start..."
    for i in {1..30}; do
        if is_server_running; then
            log_success "Server started successfully (PID: $SERVER_PID)"
            return 0
        fi
        sleep 0.5
    done
    
    log_error "Server failed to start. Check /tmp/uniai_mcp.log"
    return 1
}

# Get server PID
get_server_pid() {
    pgrep -f "src.uniai_mcp.main" || pgrep -f "uv run.*uniai-mcp"
}

# Stop server
stop_server() {
    local pid=$1
    if [ -n "$pid" ]; then
        log_info "Stopping server (PID: $pid)..."
        kill $pid 2>/dev/null || true
        sleep 1
    fi
}

# Check if SQLite supports WAL mode
supports_wal() {
    sqlite3 "$DB_PATH" "PRAGMA journal_mode = WAL;" 2>/dev/null
    sqlite3 "$DB_PATH" "PRAGMA journal_mode;" 2>/dev/null | grep -q "wal"
}

# Switch SQLite to WAL mode
enable_wal_mode() {
    log_info "Enabling WAL mode..."
    sqlite3 "$DB_PATH" "PRAGMA journal_mode = WAL;"
}

# Switch SQLite to rollback journal
enable_rollback_mode() {
    log_info "Enabling rollback journal mode..."
    sqlite3 "$DB_PATH" "PRAGMA journal_mode = DELETE;"
}

# Get current journal mode
get_journal_mode() {
    sqlite3 "$DB_PATH" "PRAGMA journal_mode;" 2>/dev/null || echo "unknown"
}

# Run single load test
run_single_test() {
    local concurrency=$1
    local requests=$2
    local scenario=$3
    local mode=$4
    
    log_info "Running: $scenario (concurrency=$concurrency, requests=$requests, mode=$mode)"
    
    local output_file=$(mktemp)
    
    # Use simplified load test (direct function calls)
    uv run python scripts/simple_load_test.py \
        --concurrency "$concurrency" \
        --requests "$requests" \
        --scenario "$scenario" \
        --warmup 10 \
        --output "$output_file" \
        2>&1
    
    cat "$output_file"
    rm -f "$output_file"
}

# Generate report header
generate_report_header() {
    cat <<EOF
# uniAI-MCP Load Test Results

**Generated:** $(date '+%Y-%m-%d %H:%M:%S')

## Overview

This benchmark suite evaluates the concurrent performance, latency, and scalability 
of the uniAI-MCP server.

## Configuration

- **Server:** uniAI-MCP (streamable HTTP on port $SERVER_PORT)
- **Database:** SQLite ($DB_PATH)
- **Host Header:** $HOST_HEADER

## Test Parameters

| Tier | Concurrency | Requests | Description |
|------|-------------|----------|-------------|
EOF
}

# Generate tier details
generate_tiers_table() {
    for tier in "${TIERS[@]}"; do
        IFS=':' read -r concurrency requests <<< "$tier"
        case $concurrency in
            5) desc="Baseline" ;;
            10) desc="Moderate" ;;
            25) desc="High" ;;
            50) desc="Saturation" ;;
            100) desc="Overload" ;;
            *) desc="Custom" ;;
        esac
        echo "| $concurrency | $requests | $desc |"
    done
}

# Generate scenarios table
generate_scenarios_table() {
    cat <<EOF

## Scenarios

| Scenario | Description |
|----------|-------------|
| availability | Metadata query (1 SQLite query, 0 file reads) |
| syllabus | Single document (1 query + 1 file, 5-35 KB) |
| notes | Unit notes (1 query + 1 file, 5-35 KB) |
| pyq | Heavy aggregation (1 query + 34 files, ~196 KB) |
| mixed | Realistic distribution (20% avail, 30% syllabus, 35% notes, 15% pyq) |

## Test Execution

EOF
}

# Compare WAL vs Rollback performance
compare_modes() {
    local mode1=$1
    local mode2=$2
    
    log_info "Comparing $mode1 vs $mode2..."
    
    for tier in "${TIERS[@]}"; do
        IFS=':' read -r concurrency requests <<< "$tier"
        
        log_info "Mode: $mode1, Tier: $concurrency concurrent"
        # Run with mode1
        enable_$mode1
        local mode1_result=$(run_single_test $concurrency $requests "mixed" "$mode1")
        
        log_info "Mode: $mode2, Tier: $concurrency concurrent"
        # Run with mode2
        enable_$mode2
        local mode2_result=$(run_single_test $concurrency $requests "mixed" "$mode2")
        
        # Extract p50 latency from both results
        local mode1_p50=$(echo "$mode1_result" | grep "p50" | head -1 | awk '{print $2}')
        local mode2_p50=$(echo "$mode2_result" | grep "p50" | head -1 | awk '{print $2}')
        
        log_success "Mode1 ($mode1) p50: ${mode1_p50}ms | Mode2 ($mode2) p50: ${mode2_p50}ms"
    done
}

# Main execution
main() {
    log_info "=== uniAI-MCP Load Test Suite ==="
    log_info "Project: $PROJECT_ROOT"
    log_info "Database: $DB_PATH"
    log_info "Server URL: $SERVER_URL"
    
    # Check for required tools
    if ! command -v uv &> /dev/null; then
        log_error "uv package manager not found. Please install uv."
        exit 1
    fi
    
    if ! command -v sqlite3 &> /dev/null; then
        log_error "sqlite3 not found. Please install SQLite."
        exit 1
    fi
    
    # Check database exists
    if [ ! -f "$DB_PATH" ]; then
        log_error "Database not found at $DB_PATH. Please run ingest scripts first."
        exit 1
    fi
    
    # Detect or launch server
    local server_pid=$(get_server_pid)
    if [ -n "$server_pid" ]; then
        log_info "Found existing server (PID: $server_pid)"
    else
        launch_server || exit 1
        server_pid=$(get_server_pid)
    fi
    
    # Initialize results file
    {
        echo "# uniAI-MCP Load Test Results"
        echo ""
        echo "**Generated:** $(date '+%Y-%m-%d %H:%M:%S')"
        echo ""
        generate_report_header
        generate_tiers_table
        
        generate_scenarios_table
        
        echo ""
        echo "---"
        echo ""
        echo "## Results"
        echo ""
    } > "$RESULTS_FILE"
    
    # Run benchmarks for each tier and scenario
    for tier in "${TIERS[@]}"; do
        IFS=':' read -r concurrency requests <<< "$tier"
        
        echo "### Tier $concurrency Concurrent Requests" >> "$RESULTS_FILE"
        echo "" >> "$RESULTS_FILE"
        echo "| Scenario | Throughput (RPS) | p50 Latency | Error Rate |" >> "$RESULTS_FILE"
        echo "|----------|------------------|-------------|------------|" >> "$RESULTS_FILE"
        
        for scenario in "${SCENARIOS[@]}"; do
            local result=$(run_single_test $concurrency $requests "$scenario" "current")
            
            # Extract key metrics
            local throughput=$(echo "$result" | grep -oP 'Throughput \| \K[0-9.]+' || echo "0")
            local p50=$(echo "$result" | grep -oP 'p50 \| \K[0-9.]+' || echo "0")
            local error_rate=$(echo "$result" | grep -oP 'Error Rate \| \K[0-9.]+' || echo "0")
            
            echo "| $scenario | ${throughput} | ${p50} ms | ${error_rate}% |" >> "$RESULTS_FILE"
            
            log_success "Completed: $scenario (concurrency=$concurrency)"
        done
        
        echo "" >> "$RESULTS_FILE"
    done
    
    # WAL vs Rollback comparison (if supported)
    if supports_wal; then
        log_info "=== WAL vs Rollback Comparison ==="
        
        enable_wal_mode
        echo "## WAL Mode vs Rollback Journal" >> "$RESULTS_FILE"
        echo "" >> "$RESULTS_FILE"
        echo "Testing with high concurrency (50 concurrent requests):" >> "$RESULTS_FILE"
        echo "" >> "$RESULTS_FILE"
        
        # Run with WAL
        log_info "Testing with WAL mode..."
        enable_wal_mode
        run_single_test 50 1000 "mixed" "wal" >> "$RESULTS_FILE"
        
        # Run with rollback
        log_info "Testing with rollback journal..."
        enable_rollback_mode
        run_single_test 50 1000 "mixed" "rollback" >> "$RESULTS_FILE"
        
        log_success "WAL comparison completed"
    else
        log_warning "SQLite does not support WAL mode. Skipping WAL comparison."
    fi
    
    # Final summary
    {
        echo "---" >> "$RESULTS_FILE"
        echo "" >> "$RESULTS_FILE"
        echo "## Summary" >> "$RESULTS_FILE"
        echo "" >> "$RESULTS_FILE"
        echo "Load test completed at $(date '+%Y-%m-%d %H:%M:%S')" >> "$RESULTS_FILE"
        echo "Results saved to: $RESULTS_FILE" >> "$RESULTS_FILE"
    } >> "$RESULTS_FILE"
    
    # Cleanup
    stop_server $server_pid
    
    log_success "=== Load Test Suite Complete ==="
    log_success "Results saved to: $RESULTS_FILE"
    cat "$RESULTS_FILE"
}

# Run main
main "$@"
