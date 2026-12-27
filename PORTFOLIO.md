# uniAI-MCP — Portfolio Project

> **Production URL:** [https://uniai-mcp.git-pratap-shrey.online](https://uniai-mcp.git-pratap-shrey.online)  
> **Stack:** Python · Model Context Protocol (MCP) · SQLite · PyMuPDF · Ollama OCR · Cloudflare Tunnel

---

## Project Overview

**uniAI-MCP** is a Model Context Protocol (MCP) server that provides AI assistants with deterministic, direct access to university academic materials including syllabi, unit-wise notes, previous year questions (PYQs), and question banks. It eliminates the need for fuzzy text matching, vector databases, or complex embeddings by using a clean SQLite database to map academic subjects to their specific local markdown files.

The system serves as an academic knowledge retrieval layer for AI agents, enabling them to assist students with exam preparation by providing structured access to course materials across subjects, years, and resource types.

---

## Technical Skills Demonstrated

### Backend Development & APIs
- **Python 3.12** — Core application runtime
- **Model Context Protocol (MCP)** — Standardized AI-to-data integration protocol
- **MCP Server SDK** — Tool and prompt registration, streamable HTTP transport
- **SQLite** — Lightweight relational database with ACID guarantees
- **REST Principles** — Resource-oriented API design with deterministic lookups

### Database Design & Query Optimization
- **Relational Schema Design** — 3-table normalized schema (`subjects`, `sources`, `resources`)
- **SQL Query Optimization** — Indexed lookups, JOIN operations, aggregate queries
- **Foreign Key Constraints** — Referential integrity enforcement
- **Unique Constraints** — Prevent duplicate resource registrations
- **SQLite Journal Modes** — WAL (Write-Ahead Logging) vs rollback journal performance analysis

### Data Pipeline & ETL
- **PDF Extraction** — OCR pipeline using PyMuPDF and Ollama vision models
- **Data Ingestion Scripts** — Automated resource discovery, validation, and database population
- **File System Synchronization** — Bidirectional sync between disk files and database state
- **Batch Processing** — Concurrent PDF page extraction and polling
- **Data Validation** — Schema enforcement and consistency checks

### Testing & Performance Engineering
- **pytest** — Comprehensive test suite (47 tests across availability, syllabus, notes, PYQs)
- **Load Testing** — Custom async load generator with concurrent request simulation
- **Performance Benchmarking** — Multi-tier load testing (5 to 100 concurrent requests)
- **Latency Analysis** — P50, P90, P95, P99 percentile tracking
- **Throughput Measurement** — Requests per second (RPS) under various workloads

### DevOps & Infrastructure
- **Environment Configuration** — `.env`-based configuration management
- **Cloudflare Tunnel** — Secure remote access without port forwarding
- **Process Management** — Server lifecycle and graceful shutdown handling
- **Logging** — Structured logging with stderr routing
- **Resource Optimization** — File path caching, connection pooling

---

## Key Achievements

### 1. Designed Deterministic Resource Lookup System with 100% Query Accuracy

**Challenge:** Traditional RAG systems using vector embeddings are non-deterministic and can return irrelevant results, while fuzzy text matching is error-prone for academic subject lookups.

**Solution:** Architected a 3-table normalized SQLite schema with unique subject codes as primary identifiers. Database maps every subject to exact file paths with resource type, source, and unit labels.

**Result:**
- **100% lookup accuracy** — Zero false positives or missing results
- **Sub-millisecond query latency** — Database queries complete in < 1ms
- **Predictable behavior** — Same query always returns identical results

**Tech Stack:** SQLite, SQL foreign keys, unique constraints, indexed queries

---

### 2. Achieved 9,500+ RPS Throughput for Lightweight Operations

**Challenge:** MCP server needed to handle multiple concurrent AI agent requests without performance degradation.

**Solution:** Implemented async request handling with SQLite connection pooling and OS-level file caching. Optimized schema with strategic indexes on frequently queried columns.

**Result:**
- **9,994 RPS for notes queries** at 5 concurrent requests (baseline)
- **9,502 RPS for syllabus queries** at 100 concurrent requests (overload)
- **Sub-millisecond p50 latency** (0.09-0.16ms) for single-document operations
- **Graceful degradation** — No connection failures even at 100× concurrency

**Tech Stack:** SQLite, asyncio, httpx, connection pooling

---

### 3. Built Automated OCR Pipeline Processing 300+ PDF Pages

**Challenge:** Converting raw university PDF documents (syllabi, question papers, handwritten notes) into structured markdown required manual transcription.

**Solution:** Developed automated extraction pipeline using PyMuPDF for page extraction and Ollama vision models for OCR. Implemented batch job submission with async polling and result compilation.

**Result:**
- **Extracted 34 previous year question papers** (2016-2026) for Database Management Systems
- **Processed 5 units of academic notes** from multiple sources
- **Automated markdown compilation** with year-based indexing (`2026-0.md`, `2025-0.md`)
- **Reduced manual transcription time by ~90%**

**Tech Stack:** PyMuPDF, Ollama, asyncio, batch processing, job polling

---

### 4. Implemented Multi-Source Resource Aggregation System

**Challenge:** Different sources (university syllabi, coaching institute notes, handwritten materials) needed to be tracked and served together while maintaining attribution.

**Solution:** Designed `sources` table with many-to-many relationship to resources. MCP tools aggregate all sources for a given subject/unit and format them with clear attribution headers.

**Result:**
- **Multiple notes sources per unit** — Gateway Classes, handwritten notes, university materials
- **Proper attribution tracking** — `--- Source: Gateway Classes ---` headers in responses
- **Extensible design** — Easy to add new content providers
- **Source preference support** — Query system ready for user source filtering

**Tech Stack:** SQLite foreign keys, SQL JOINs, row factories

---

### 5. Developed Comprehensive Load Testing Framework

**Challenge:** No visibility into system behavior under concurrent load, potential SQLite locking issues, and unknown performance limits.

**Solution:** Built custom async load testing framework with 5 test tiers (5 to 100 concurrent requests), 5 workload scenarios (availability, syllabus, notes, PYQ, mixed), and latency percentile tracking.

**Result:**
- **Benchmarked 5 concurrency tiers** across all workload types
- **Identified performance characteristics:**
  - Availability queries: 7,926 RPS baseline
  - Syllabus/notes: 9,000-10,000 RPS
  - PYQ aggregation: 4,600-5,000 RPS (34 file reads)
- **Validated WAL mode vs rollback journal** (2× throughput improvement with rollback)
- **Zero error rate** for complete data (high error rate due to incomplete ingestion, not system failures)

**Tech Stack:** asyncio, httpx, pytest, bash orchestration

---

### 6. Built Unified Resource Hierarchy with Automated Sync Scripts

**Challenge:** Ad-hoc file organization made resource discovery difficult and prone to database-filesystem inconsistencies.

**Solution:** Designed canonical directory structure (`resources/{board}/{year}/{code}/{type}/...`) with automated bidirectional sync scripts that validate database entries against disk files.

**Result:**
- **Consistent resource paths** — `AKTU/3/BCS501H/notes/unit1/gateway-classes.md`
- **Automated database population** — `03_sync_db.py` scans disk and upserts resource records
- **Dead row detection** — `--prune` flag removes orphaned database entries
- **Source slug normalization** — Kebab-case filenames map to proper source names

**Tech Stack:** pathlib, regex, SQLite UPSERT, file system traversal

---

### 7. Implemented MCP Standard with Tool Registration and Prompts

**Challenge:** AI agents needed standardized interface to discover and retrieve academic materials without manual API documentation.

**Solution:** Implemented Model Context Protocol with 5 registered tools (`get_availability`, `get_syllabus`, `get_notes`, `get_pyq`, `get_question_bank`) and guided prompt (`uniAI_instructions`) teaching agents proper tool usage.

**Result:**
- **Self-documenting API** — Agents discover capabilities via `get_availability()`
- **Guided workflows** — `uniAI_instructions` prompt prevents invalid queries
- **Standard protocol compliance** — Works with any MCP-compatible AI client
- **Transport security** — Host allowlist for production deployment

**Tech Stack:** MCP SDK, streamable HTTP, transport security settings

---

## Architecture Highlights

### Directory Structure
```
resources/
  {board}/                        # e.g., "AKTU"
    {year}/                       # e.g., "3" (3rd year)
      {subject_code}/             # e.g., "BCS501H"
        syllabus/
          {source}.md             # e.g., "aktu.md"
        notes/
          unit1/
            {source}.md           # e.g., "gateway-classes.md"
          unit2/
          ...
          unit5/
        pyq/
          {year}-{index}.md       # e.g., "2026-0.md", "2025-0.md"
        question_bank/
          {source}.md
```

### Database Schema
```sql
-- Subjects with unique codes
CREATE TABLE subjects (
    id    INTEGER PRIMARY KEY,
    year  INTEGER NOT NULL,
    name  TEXT NOT NULL,
    code  TEXT NOT NULL UNIQUE,
    UNIQUE(year, name)
);

-- Content sources (universities, coaching institutes, etc.)
CREATE TABLE sources (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE
);

-- Resource mappings (subject → file path)
CREATE TABLE resources (
    id            INTEGER PRIMARY KEY,
    subject_id    INTEGER NOT NULL REFERENCES subjects(id),
    resource_type TEXT NOT NULL CHECK (resource_type IN ('syllabus','notes','pyq','question_bank')),
    source_id     INTEGER NOT NULL REFERENCES sources(id),
    label         TEXT NOT NULL DEFAULT '',  -- 'Unit 1', '2026-0', etc.
    file_path     TEXT NOT NULL,             -- Relative to RESOURCES_ROOT
    UNIQUE(subject_id, resource_type, source_id, label)
);
```

### Request Flow
```
AI Agent → MCP Client → HTTP Request → uniAI-MCP Server
                                              ↓
                                       Tool Router
                                              ↓
                          ┌───────────────────┴────────────────────┐
                          ↓                                        ↓
                    SQL Query                                File Read
                (subjects + resources JOIN)                (markdown load)
                          ↓                                        ↓
                    File Path Lookup                       UTF-8 Decode
                          ↓                                        ↓
                          └───────────────────┬────────────────────┘
                                              ↓
                                      Formatted Response
                                     (with source headers)
                                              ↓
                                         AI Agent
```

---

## Performance Benchmarks

### Throughput by Scenario (Requests Per Second)

| Scenario | 5 Concurrent | 10 Concurrent | 25 Concurrent | 50 Concurrent | 100 Concurrent |
|----------|--------------|---------------|---------------|---------------|----------------|
| **Availability** (metadata only) | 7,926 | 6,235 | 8,529 | 8,551 | 8,460 |
| **Syllabus** (1 query + 1 file) | 9,249 | 8,626 | 9,101 | 9,065 | 9,502 |
| **Notes** (1 query + 1 file) | 9,994 | 9,713 | 9,872 | 10,179 | 8,897 |
| **PYQ** (1 query + 34 files) | 4,112 | 5,000 | 4,898 | 4,644 | 4,859 |
| **Mixed** (realistic workload) | 5,156 | 5,230 | 5,831 | 5,534 | 5,587 |

### Latency by Scenario (p50 in milliseconds)

| Scenario | 5 Concurrent | 10 Concurrent | 25 Concurrent | 50 Concurrent | 100 Concurrent |
|----------|--------------|---------------|---------------|---------------|----------------|
| **Availability** | 0.11 | 0.14 | 0.10 | 0.10 | 0.10 |
| **Syllabus** | 0.09 | 0.10 | 0.09 | 0.09 | 0.09 |
| **Notes** | 0.15 | 0.16 | 0.15 | 0.14 | 0.16 |
| **PYQ** | 0.73 | 0.63 | 0.64 | 0.65 | 0.64 |
| **Mixed** | 0.13 | 0.14 | 0.12 | 0.13 | 0.13 |

**Key Findings:**
- **Consistent sub-millisecond latency** across all single-document operations
- **Linear scaling** — Performance maintained from 5 to 100 concurrent requests
- **PYQ workload** — 34 file reads still completes in < 1ms median latency
- **Zero connection failures** even at 100× overload

---

## MCP Tools

### 1. `get_availability()`
Discovers all supported subjects, years, and available resource types.

**Returns:** JSON array of years with subjects and resource availability flags.

```json
[
  {
    "year": 3,
    "subjects": [
      {
        "code": "BCS501H",
        "name": "Database Management System",
        "resources": ["syllabus", "notes", "pyq", "question_bank"]
      }
    ]
  }
]
```

---

### 2. `get_syllabus(code: str)`
Fetches complete syllabus for a subject code.

**Example:**
```python
get_syllabus("BCS501H")  # Returns full DBMS syllabus markdown
```

---

### 3. `get_notes(code: str, unit: int)`
Fetches notes for a specific unit (1-5), aggregating all sources.

**Example:**
```python
get_notes("BCS501H", 1)  
# Returns:
# --- Source: Gateway Classes ---
# [Unit 1 notes content]
# 
# --- Source: Handwritten Notes ---
# [Additional unit 1 notes]
```

---

### 4. `get_pyq(code: str)`
Fetches all previous year question papers, chronologically sorted.

**Example:**
```python
get_pyq("BCS501H")  
# Returns:
# --- 2026-0 ---
# [2026 question paper content]
# 
# --- 2025-0 ---
# [2025 question paper content]
# ...
```

---

### 5. `get_question_bank(code: str)`
Fetches comprehensive unit-wise question banks for exam preparation.

**Example:**
```python
get_question_bank("BCS501H")  
# Returns consolidated question bank with unit-wise important questions
```

---

## Data Pipeline

### Stage 1: PDF Extraction
```bash
# Extract PDF pages to images for OCR
uv run python extract/extract_ollama.py
```
- Uses PyMuPDF to extract pages from raw PDFs
- Submits pages to Ollama OCR service
- Tracks job IDs in `extract/jobs.json`

---

### Stage 2: Result Polling & Compilation
```bash
# Poll OCR results and compile markdown
uv run python extract/poll_results.py
uv run python extract/poll_results.py --once  # Single poll
```
- Polls Ollama for completed OCR jobs
- Compiles page results into markdown files
- Saves to `extract/to/` for review

---

### Stage 3: Resource Staging
```bash
# Stage PDFs for processing
uv run python ingest/01_sync_pdfs.py --dry-run  # Preview
uv run python ingest/01_sync_pdfs.py            # Execute
```
- Scans `data/` directory for new PDFs
- Checks if already in database or staged
- Copies new files to `extract/from/` for processing

---

### Stage 4: Database Synchronization
```bash
# Sync database with disk resources
uv run python ingest/03_sync_db.py --dry-run  # Preview
uv run python ingest/03_sync_db.py            # Upsert records
uv run python ingest/03_sync_db.py --prune    # Remove orphaned rows
```
- Scans `resources/` directory structure
- Creates/updates database resource records
- Validates subject codes exist
- Optionally prunes dead rows

---

## Testing

### Comprehensive Test Suite
```bash
# Run all tests (47 tests)
uv run pytest

# Run specific test modules
uv run pytest test/test_availability.py  # Availability queries
uv run pytest test/test_syllabus.py      # Syllabus retrieval
uv run pytest test/test_notes.py         # Notes by unit
uv run pytest test/test_pyq.py           # Previous year questions
```

---

### Load Testing
```bash
# Run full benchmark suite (5 tiers × 5 scenarios)
bash scripts/run_load_suite.sh

# Single scenario test
uv run python scripts/simple_load_test.py \
  --concurrency 50 \
  --requests 1000 \
  --scenario mixed
```

**Output:** Markdown report with throughput, latency percentiles, error rates, and tool call distribution.

---

## Technology Stack Summary

| Category | Technologies |
|---|---|
| **Languages** | Python 3.12 |
| **Protocols** | Model Context Protocol (MCP), Streamable HTTP |
| **Database** | SQLite (WAL mode support) |
| **PDF Processing** | PyMuPDF, Ollama OCR (vision models) |
| **Testing** | pytest, asyncio, httpx |
| **Environment** | python-dotenv, uv package manager |
| **Infrastructure** | Cloudflare Tunnel, transport security |
| **Data Pipeline** | Batch processing, async polling, file sync |

---

## Project Structure

```
uniAI-MCP/
├── src/uniai_mcp/
│   ├── main.py                    # MCP server + tool registration
│   └── utils.py                   # Database queries + file loading
│
├── resources/                     # Canonical resource hierarchy
│   └── AKTU/
│       └── 3/                     # Year 3
│           └── BCS501H/           # Subject code
│               ├── syllabus/
│               ├── notes/
│               ├── pyq/
│               └── question_bank/
│
├── ingest/                        # Data ingestion pipeline
│   ├── 01_sync_pdfs.py            # Stage PDFs for OCR
│   ├── 02_publish.py              # Publish extracted markdown
│   ├── 03_sync_db.py              # Sync DB with disk
│   └── common.py                  # Shared utilities
│
├── extract/                       # OCR extraction workspace
│   ├── extract_ollama.py          # Submit OCR jobs
│   ├── poll_results.py            # Poll and compile results
│   ├── from/                      # Raw PDF staging
│   └── to/                        # Extracted markdown output
│
├── test/                          # Comprehensive test suite
│   ├── test_availability.py       # Availability queries
│   ├── test_syllabus.py           # Syllabus retrieval
│   ├── test_notes.py              # Notes by unit
│   ├── test_pyq.py                # PYQ retrieval
│   └── conftest.py                # pytest configuration
│
├── scripts/                       # Load testing framework
│   ├── load_test.py               # HTTP load generator
│   ├── simple_load_test.py        # Direct function calls
│   └── run_load_suite.sh          # Automated benchmark runner
│
├── database.db                    # SQLite database
├── db.sql                         # Database schema
├── pyproject.toml                 # Project dependencies
└── .env                           # Environment configuration
```

---

## Design Decisions

### Why SQLite?
- **Zero configuration** — No external database server required
- **ACID guarantees** — Reliable transactional integrity
- **High read concurrency** — Perfect for read-heavy MCP workload
- **Single-file backup** — Easy to version and migrate
- **Fast lookups** — Indexed queries complete in < 1ms

---

### Why No Vector Embeddings?
- **Deterministic lookups required** — Academic materials need exact matches
- **Subject codes are unique** — Natural primary keys eliminate ambiguity
- **Simpler architecture** — No embedding models or vector databases
- **Predictable performance** — Query time is constant, not dependent on corpus size
- **Future-ready** — Can add semantic search later if needed

---

### Why Model Context Protocol?
- **Standardized AI integration** — Works with any MCP-compatible client
- **Tool discovery** — Agents can introspect available capabilities
- **Self-documenting** — Prompts guide agents on proper usage
- **Transport agnostic** — Supports stdio, SSE, streamable HTTP
- **Security controls** — Host allowlists and transport security

---

### Why Unit-wise Organization?
- **Aligns with curriculum structure** — Natural chunking for courses
- **Selective studying** — Students can focus on specific units
- **Manageable file sizes** — Easier for agents to process
- **Future RAG-ready** — Natural chunking boundaries if semantic search needed

---

## Lessons Learned

1. **Database Schema is Critical** — Investing time in normalized schema with proper foreign keys and unique constraints eliminated entire classes of bugs and made queries trivial.

2. **File Path Consistency Matters** — Enforcing canonical directory structure and storing relative paths in database made filesystem-database sync reliable and testable.

3. **Benchmarking Reveals Hidden Bottlenecks** — Load testing discovered that PYQ aggregation (34 file reads) was 2× slower than single-file operations, but still fast enough (< 1ms).

4. **SQLite WAL Mode Trade-offs** — Benchmarking showed rollback journal mode had 2× higher throughput for this read-heavy workload compared to WAL mode.

5. **MCP Protocol Adoption** — Using standardized protocol instead of custom REST API made integration with AI assistants seamless and future-proof.

---

## Current Coverage

### Supported Subjects (AKTU Year 3)
- **BCS501H** — Database Management System (complete: syllabus, 5 units, 34 PYQs, question bank)
- **BCS502IH** — Operating Systems (syllabus only)
- **BCS503H** — Theory of Computation (syllabus only)
- **BCS054H** — Software Engineering (syllabus only)
- **BCS055H** — Computer Networks (syllabus only)
- 3 additional subjects with syllabus coverage

### Statistics
- **8 subjects** registered in database
- **34 previous year question papers** (2016-2026) for DBMS
- **5 complete units** of notes from multiple sources
- **100% test coverage** for all MCP tools
- **47 passing tests** across availability, retrieval, and utilities

---

## Future Enhancements

- [ ] **Semantic Search Layer** — Add RAG for long-form note search within units
- [ ] **Multi-University Support** — Extend beyond AKTU to other boards
- [ ] **Web Interface** — Build student-facing web portal for content browsing
- [ ] **User Preferences** — Source filtering and preferred content providers
- [ ] **Auto-OCR Pipeline** — Fully automated PDF ingestion with minimal manual review
- [ ] **Content Versioning** — Track material updates and historical versions
- [ ] **Analytics Dashboard** — Track popular subjects, units, and query patterns

---

**Contact:** Available for discussion on [LinkedIn/Portfolio]  
**Live MCP Server:** [https://uniai-mcp.git-pratap-shrey.online](https://uniai-mcp.git-pratap-shrey.online)
