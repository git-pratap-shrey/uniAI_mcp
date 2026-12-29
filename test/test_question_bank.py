# Run command: uv run pytest test/test_question_bank.py
import json
import os
from pathlib import Path

import pytest

from uniai_mcp.main import get_availability, get_question_bank

RESOURCES_ROOT = Path(os.environ["RESOURCES_ROOT"])


def _question_bank_cases():
    data = json.loads(get_availability())
    cases = []
    for year in data:
        for subject in year["subjects"]:
            cases.append((subject["code"], "question_bank" in subject["resources"]))
    return cases


def _question_bank_expected(code):
    files = sorted(RESOURCES_ROOT.glob(f"*/*/{code}/question_bank/*.md"))
    parts = []
    for f in files:
        # Extract source name from path pattern (e.g., gateway-classes → Gateway Classes)
        source_stem = f.stem
        source_name_map = {
            "gateway-classes": "Gateway Classes",
            "akgec": "AKGEC",
            "coreconcepts": "Core Concepts",
            "aktu": "AKTU",
            "edushine": "Edushine",
            "question-bank": "Gateway Classes",
        }
        source_name = source_name_map.get(source_stem, source_stem.replace("-", " ").title())
        parts.append(f"--- Source: {source_name} ---\n{f.read_text(encoding='utf-8')}")
    return "\n\n".join(parts)


@pytest.mark.parametrize("code,has_question_bank", _question_bank_cases())
def test_question_bank_cross_verify(code, has_question_bank):
    result = get_question_bank(code)
    if has_question_bank:
        expected = _question_bank_expected(code)
        assert expected, f"no question_bank files on disk for {code}"
        assert not result.startswith("ERROR")
        assert result == expected
    else:
        assert result.startswith("ERROR")
