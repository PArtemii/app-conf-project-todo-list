import time

import pytest

from ai.crew_result import CrewResult, check_result

SCHEMA = {"paths": {"/version": {"get": {}}}}
TEST_FILE = "generated/test_version.py"

CLEAN_CODE = "def test_version():\n    assert True\n"
BAD_CODE = "import os\n\ndef test_version():\n    assert True\n"


def make_result(**changes):
    data = {
        "search_status": "found",
        "test_file": TEST_FILE,
        "test_cases": [
            {
                "name": "test_version",
                "method": "GET",
                "path": "/version",
                "expected_status": 200,
                "expected_fields": [{"field": "team", "value": "404"}],
                "source": "main.py",
            }
        ],
        "linter_result": "замечаний нет",
        "note": "Проверка GET /version.",
    }
    return CrewResult.model_validate(data | changes)


@pytest.fixture
def root(tmp_path):
    (tmp_path / "generated").mkdir()
    return tmp_path


@pytest.mark.parametrize(
    "linter_result",
    ["замечаний нет", "нет", "All checks passed!"],
)
def test_linter_result_matches_clean_file(root, linter_result):
    started = time.time() - 60
    (root / TEST_FILE).write_text(CLEAN_CODE, encoding="utf-8")
    result = make_result(linter_result=linter_result)

    assert check_result(result, SCHEMA, started, root) == []


def test_linter_result_rejects_false_clean_report(root):
    started = time.time() - 60
    (root / TEST_FILE).write_text(BAD_CODE, encoding="utf-8")
    result = make_result()

    problems = check_result(result, SCHEMA, started, root)

    assert any("linter_result" in problem for problem in problems)


def test_linter_result_rejects_false_error_report(root):
    started = time.time() - 60
    (root / TEST_FILE).write_text(CLEAN_CODE, encoding="utf-8")
    result = make_result(linter_result="F401")

    problems = check_result(result, SCHEMA, started, root)

    assert any("linter_result" in problem for problem in problems)


def test_linter_result_matches_file_with_errors(root):
    started = time.time() - 60
    (root / TEST_FILE).write_text(BAD_CODE, encoding="utf-8")
    result = make_result(linter_result="F401")

    assert check_result(result, SCHEMA, started, root) == []


def test_not_found_with_nonempty_test_cases_is_rejected(root):
    started = time.time() - 60
    result = make_result(
        search_status="not_found",
        test_file="",
    )

    problems = check_result(result, SCHEMA, started, root)

    assert any(
        "not_found" in problem and "test_cases" in problem for problem in problems
    )
