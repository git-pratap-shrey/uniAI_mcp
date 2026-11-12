============================= test session starts ==============================
platform linux -- Python 3.12.14, pytest-9.1.1, pluggy-1.7.0 -- /home/anon/PROJECTS/uniAI-MCP/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/anon/PROJECTS/uniAI-MCP
configfile: pyproject.toml
testpaths: test
plugins: anyio-4.15.1
collecting ... collected 47 items

test/test_availability.py::test_get_availability_returns_list PASSED     [  2%]
test/test_availability.py::test_get_availability_contains_subjects PASSED [  4%]
test/test_availability.py::test_get_availability_subjects_have_resources PASSED [  6%]
test/test_load_test_utils.py::TestJournalMode::test_get_journal_mode_returns_valid_mode PASSED [  8%]
test/test_load_test_utils.py::TestJournalMode::test_set_journal_mode_switches_mode PASSED [ 10%]
test/test_load_test_utils.py::TestJournalMode::test_enable_wal_mode PASSED [ 12%]
test/test_load_test_utils.py::TestJournalMode::test_enable_rollback_mode PASSED [ 14%]
test/test_load_test_utils.py::TestLoadTestRequestGeneration::test_get_test_requests_availability PASSED [ 17%]
test/test_load_test_utils.py::TestLoadTestRequestGeneration::test_get_test_requests_syllabus PASSED [ 19%]
test/test_load_test_utils.py::TestLoadTestRequestGeneration::test_get_test_requests_notes PASSED [ 21%]
test/test_load_test_utils.py::TestLoadTestRequestGeneration::test_get_test_requests_pyq PASSED [ 23%]
test/test_load_test_utils.py::TestLoadTestRequestGeneration::test_get_test_requests_mixed_distribution PASSED [ 25%]
test/test_load_test_utils.py::TestLoadTestRequestGeneration::test_get_test_requests_invalid_scenario PASSED [ 27%]
test/test_load_test_utils.py::TestLoadTestResult::test_to_dict_structure PASSED [ 29%]
test/test_load_test_utils.py::TestLoadTestResult::test_to_markdown_table PASSED [ 31%]
test/test_load_test_utils.py::TestCountToolCalls::test_count_single_tool PASSED [ 34%]
test/test_load_test_utils.py::TestCountToolCalls::test_count_multiple_tools PASSED [ 36%]
test/test_notes.py::test_notes_cross_verify[BCS501H-1-True] PASSED       [ 38%]
test/test_notes.py::test_notes_cross_verify[BCS501H-2-True] PASSED       [ 40%]
test/test_notes.py::test_notes_cross_verify[BCS501H-3-True] PASSED       [ 42%]
test/test_notes.py::test_notes_cross_verify[BCS501H-4-True] PASSED       [ 44%]
test/test_notes.py::test_notes_cross_verify[BCS501H-5-True] PASSED       [ 46%]
test/test_notes.py::test_notes_cross_verify[BCS551H-1-False] PASSED      [ 48%]
test/test_notes.py::test_notes_cross_verify[BCS503H-1-False] PASSED      [ 51%]
test/test_notes.py::test_notes_cross_verify[BCS553H-1-False] PASSED      [ 53%]
test/test_notes.py::test_notes_cross_verify[BCS055H-1-False] PASSED      [ 55%]
test/test_notes.py::test_notes_cross_verify[BCS054H-1-False] PASSED      [ 57%]
test/test_notes.py::test_notes_cross_verify[BCS502IH-1-False] PASSED     [ 59%]
test/test_notes.py::test_notes_cross_verify[BCS552H-1-False] PASSED      [ 61%]
test/test_notes.py::test_notes_invalid_unit PASSED                       [ 63%]
test/test_pyq.py::test_pyq_cross_verify[BCS501H-True] PASSED             [ 65%]
test/test_pyq.py::test_pyq_cross_verify[BCS551H-False] PASSED            [ 68%]
test/test_pyq.py::test_pyq_cross_verify[BCS503H-False] PASSED            [ 70%]
test/test_pyq.py::test_pyq_cross_verify[BCS553H-False] PASSED            [ 72%]
test/test_pyq.py::test_pyq_cross_verify[BCS055H-False] PASSED            [ 74%]
test/test_pyq.py::test_pyq_cross_verify[BCS054H-False] PASSED            [ 76%]
test/test_pyq.py::test_pyq_cross_verify[BCS502IH-False] PASSED           [ 78%]
test/test_pyq.py::test_pyq_cross_verify[BCS552H-False] PASSED            [ 80%]
test/test_syllabus.py::test_syllabus_cross_verify[year0-subject0] PASSED [ 82%]
test/test_syllabus.py::test_syllabus_cross_verify[year1-subject1] PASSED [ 85%]
test/test_syllabus.py::test_syllabus_cross_verify[year2-subject2] PASSED [ 87%]
test/test_syllabus.py::test_syllabus_cross_verify[year3-subject3] PASSED [ 89%]
test/test_syllabus.py::test_syllabus_cross_verify[year4-subject4] PASSED [ 91%]
test/test_syllabus.py::test_syllabus_cross_verify[year5-subject5] PASSED [ 93%]
test/test_syllabus.py::test_syllabus_cross_verify[year6-subject6] PASSED [ 95%]
test/test_syllabus.py::test_syllabus_cross_verify[year7-subject7] PASSED [ 97%]
test/test_syllabus.py::test_syllabus_all_codes_from_availability PASSED  [100%]

============================== 47 passed in 0.76s ==============================
