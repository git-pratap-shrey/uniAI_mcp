# Run command: uv run -m src.uniai_mcp.main
import logging, sys, json
from dotenv import load_dotenv
load_dotenv()

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from .utils import get_syllabus_path, get_notes_paths, get_pyq_paths, get_question_bank_paths, query_subject_all

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
)

logger = logging.getLogger(__name__)
mcp = MCPServer("uniAI")


@mcp.tool()
def get_syllabus(code: str) -> str:
    """
    Fetch the syllabus content for a subject. Check the availability tool first.
    """

    path = get_syllabus_path(code)
    if not path or not path.exists():
        return f"ERROR: Syllabus missing for subject code {code}."
    
    return path.read_text(encoding="utf-8")


@mcp.tool()
def get_notes(code: str, unit: int) -> str:
    """
    Fetch the academic notes for a subject. Each subject has units 1-5.
    Returns all available sources for the unit.
    Check the availability tool first.
    """

    if unit < 1 or unit > 5:
        return f"ERROR: Invalid unit {unit}. Valid units are 1-5."
    
    paths = get_notes_paths(code, unit)
    if not paths:
        return f"ERROR: Notes missing for subject code {code}, unit {unit}."
    
    results = []
    for path, source_name in paths:
        if path.exists():
            content = path.read_text(encoding="utf-8")
            results.append(f"--- Source: {source_name} ---\n{content}")
    
    if not results:
        return f"ERROR: Notes missing for subject code {code}, unit {unit}."
    
    return "\n\n".join(results)


@mcp.tool()
def get_pyq(code: str) -> str:
    """
    Fetch previous year questions for a subject.
    Returns all available PYQs with their year labels.
    Check the availability tool first.
    """

    paths = get_pyq_paths(code)
    if not paths:
        return f"ERROR: Previous year questions missing for subject code {code}."
    
    results = []
    for path, label in paths:
        if path.exists():
            content = path.read_text(encoding="utf-8")
            results.append(f"--- {label} ---\n{content}")
    
    if not results:
        return f"ERROR: Previous year questions missing for subject code {code}."
    
    return "\n\n".join(results)


@mcp.tool()
def get_question_bank(code: str) -> str:
    """
    Fetch unit-wise question banks for a subject.
    Question banks contain comprehensive lists of important questions organized by units.
    Check the availability tool first.
    """

    paths = get_question_bank_paths(code)
    if not paths:
        return f"ERROR: Question bank missing for subject code {code}."
    
    results = []
    for path, source_name in paths:
        if path.exists():
            content = path.read_text(encoding="utf-8")
            results.append(f"--- Source: {source_name} ---\n{content}")
    
    if not results:
        return f"ERROR: Question bank missing for subject code {code}."
    
    return "\n\n".join(results)


@mcp.tool()
def get_availability() -> str:
    """
    Lists the academic content currently supported by this MCP server.
    Check this resource before attempting to access university-specific
    study material.
    """

    return json.dumps(query_subject_all())


@mcp.prompt()
def uniAI_instructions() -> str:
    return """
You are using the uniAI MCP server.

Purpose:
- Provide university study material.
- This includes subject-wise and unit-wise notes, previous year questions, question banks, and current academic syllabus.

Before searching for academic material:
1. use 'get_availability()' tool.
2. Verify that the requested university, year,
   semester, and subject are supported. If unsure, Ask the user for confirmation before proceeding.
3. Only then use the available search tools with the correct subject code.

Notes are organized by units (1-5). PYQs are organized by year with variants indexed (e.g., 2026-0, 2026-1).
Question banks contain comprehensive unit-wise important questions for exam preparation.
Do not claim that material is available if it is not
listed in `get_availability` tool.
"""


def main():
    security = TransportSecuritySettings(
        allowed_hosts=[
            "uniai-mcp.git-pratap-shrey.online",
            "uniai-mcp.git-pratap-shrey.online:*",
        ],
    )

    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=3001,
        transport_security=security,
    )


if __name__ == "__main__":
    main()
