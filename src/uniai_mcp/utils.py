# Run tests: uv run pytest
import os
from pathlib import Path
from typing import Any
import sqlite3

BASE_DIR = Path(os.environ["BASE_DIR"])
DB_PATH = Path(os.environ["DB_PATH"])
RESOURCES_ROOT = Path(os.environ["RESOURCES_ROOT"])


def get_syllabus_path(code: str) -> Path | None:
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute('''
        SELECT r.file_path 
        FROM resources r 
        JOIN subjects s ON r.subject_id = s.id 
        WHERE s.code = ? AND r.resource_type = 'syllabus'
    ''', (code,))
    
    row = cursor.fetchone()
    connection.close()
    
    if not row:
        return None

    path_in_db = row[0]
    return RESOURCES_ROOT / path_in_db


def load_resource(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def get_notes_paths(code: str, unit: int) -> list[tuple[Path, str]]:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute('''
        SELECT r.file_path, src.name as source_name
        FROM resources r 
        JOIN subjects s ON r.subject_id = s.id
        JOIN sources src ON r.source_id = src.id
        WHERE s.code = ? AND r.resource_type = 'notes' AND r.label = ?
        ORDER BY src.name
    ''', (code, f'Unit {unit}'))
    
    rows = cursor.fetchall()
    connection.close()
    
    if not rows:
        return []

    return [(RESOURCES_ROOT / row["file_path"], row["source_name"]) for row in rows]


def get_question_bank_paths(code: str) -> list[tuple[Path, str]]:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute('''
        SELECT r.file_path, src.name as source_name
        FROM resources r
        JOIN subjects s ON r.subject_id = s.id
        JOIN sources src ON r.source_id = src.id
        WHERE s.code = ? AND r.resource_type = 'question_bank'
        ORDER BY src.name
    ''', (code,))

    rows = cursor.fetchall()
    connection.close()

    if not rows:
        return []

    return [(RESOURCES_ROOT / row["file_path"], row["source_name"]) for row in rows]


def get_pyq_paths(code: str) -> list[tuple[Path, str]]:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute('''
        SELECT r.file_path, r.label
        FROM resources r 
        JOIN subjects s ON r.subject_id = s.id 
        WHERE s.code = ? AND r.resource_type = 'pyq'
        ORDER BY r.label
    ''', (code,))
    
    rows = cursor.fetchall()
    connection.close()
    
    if not rows:
        return []

    return [(RESOURCES_ROOT / row["file_path"], row["label"]) for row in rows]


def query_subject_all() -> list[dict[str, Any]]:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    cursor = connection.cursor()

    cursor.execute('''
        SELECT year, code, name, 
               MAX(CASE WHEN r.resource_type = 'syllabus' THEN 1 ELSE 0 END) as has_syllabus,
               MAX(CASE WHEN r.resource_type = 'notes' THEN 1 ELSE 0 END) as has_notes,
               MAX(CASE WHEN r.resource_type = 'pyq' THEN 1 ELSE 0 END) as has_pyq,
               MAX(CASE WHEN r.resource_type = 'question_bank' THEN 1 ELSE 0 END) as has_question_bank
        FROM subjects s
        LEFT JOIN resources r ON s.id = r.subject_id
        GROUP BY s.id
        ORDER BY year, name
    ''')
    
    rows = cursor.fetchall()
    connection.close()

    grouped = {}
    for row in rows:
        year = row["year"]
        if year not in grouped:
            grouped[year] = []
        
        resources = []
        if row["has_syllabus"]:
            resources.append("syllabus")
        if row["has_notes"]:
            resources.append("notes")
        if row["has_pyq"]:
            resources.append("pyq")
        if row["has_question_bank"]:
            resources.append("question_bank")
        
        grouped[year].append({
            "code": row["code"], 
            "name": row["name"],
            "resources": resources
        })

    return [{"year": y, "subjects": s} for y, s in grouped.items()]


def get_journal_mode() -> str:
    """Get current SQLite journal mode."""
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    cursor.execute("PRAGMA journal_mode;")
    mode = cursor.fetchone()[0]
    connection.close()
    return mode


def set_journal_mode(mode: str) -> str:
    """
    Set SQLite journal mode.
    
    Args:
        mode: One of 'DELETE', 'TRUNCATE', 'PERSIST', 'MEMORY', 'WAL', 'OFF'
    
    Returns:
        The previous journal mode
    """
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    
    # Get current mode
    cursor.execute("PRAGMA journal_mode;")
    previous_mode = cursor.fetchone()[0]
    
    # Set new mode
    cursor.execute(f"PRAGMA journal_mode = {mode};")
    connection.commit()
    connection.close()
    
    return previous_mode


def enable_wal_mode() -> str:
    """Enable Write-Ahead Logging (WAL) mode. Returns previous mode."""
    return set_journal_mode("WAL")


def enable_rollback_mode() -> str:
    """Enable rollback journal mode (DELETE). Returns previous mode."""
    return set_journal_mode("DELETE")
