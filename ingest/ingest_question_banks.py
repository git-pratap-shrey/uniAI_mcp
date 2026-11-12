import os, shutil, sqlite3
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
DB_PATH = Path(os.environ["DB_PATH"])
RESOURCES_ROOT = Path(os.environ["RESOURCES_ROOT"])
EXTRACT_DIR = Path("/home/anon/PROJECTS/uniAI-MCP/extract/to")

SUBJECT_MAP = {
    "daa":            "BCS503H",
    "web-technology": "BCS502IH",
    "mlt":            "BCS055H",
    "oosd":           "BCS054H",
    "constitution":   "BNC501",
}

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.execute("SELECT id FROM sources WHERE name = 'AKTU'")
aktu_id = cur.fetchone()[0]

for subj_key, code in SUBJECT_MAP.items():
    src = EXTRACT_DIR / f"{subj_key}--Question-Bank.md"
    if not src.exists():
        print(f"SKIP (not found): {src.name}")
        continue

    dest_dir = RESOURCES_ROOT / "AKTU" / "3" / code / "question_bank"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / "gateway-classes.md"
    rel_path = f"AKTU/3/{code}/question_bank/gateway-classes.md"

    shutil.copy2(src, dest)

    cur.execute("SELECT id FROM subjects WHERE code = ?", (code,))
    subject_id = cur.fetchone()[0]

    cur.execute("""
        INSERT OR REPLACE INTO resources
            (subject_id, resource_type, source_id, label, file_path)
        VALUES (?, 'question_bank', ?, '', ?)
    """, (subject_id, aktu_id, rel_path))

    print(f"OK: {code} → {rel_path}")

conn.commit()
conn.close()
print("Done.")
