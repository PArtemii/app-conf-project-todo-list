"""Тесты Crew на фальшивой LLM для команды 404."""

import json

from ai import run_crew

TASK = [
    "python -m ai generate-tests",
    "Нужен тест: GET /version отвечает 200, в ответе version и team",
]

TEST_FILE = "generated/test_version.py"

SCHEMA = {
    "openapi": "3.1.0",
    "paths": {
        "/version": {
            "get": {
                "responses": {"200": {}},
            },
        },
    },
}

BACKEND_FILES = {
    "main.py": (
        "from fastapi import FastAPI\n\n"
        'APP_VERSION = "0.2.0"\n'
        'TEAM_NAME = "404"\n'
        "app = FastAPI()\n\n\n"
        '@app.get("/version")\n'
        "def version():\n"
        '    return {"version": APP_VERSION, "team": TEAM_NAME}\n'
    ),
}

TEST_CODE = (
    "from fastapi.testclient import TestClient\n"
    "from main import app\n\n\n"
    "def test_version():\n"
    '    response = TestClient(app).get("/version")\n'
    "    assert response.status_code == 200\n"
    '    assert response.json()["version"] == "0.2.0"\n'
    '    assert response.json()["team"] == "404"\n'
)

RESEARCH_NOTE = (
    "эндпоинт: GET /version; файл: main.py, функция version; "
    "статус: 200; "
    'тело: version: "0.2.0", team: "404"; '
    "источник: main.py:3-4; импорт: from main import app; "
    "статус поиска: найдено"
)

READ_MARK = "APP_VERSION"


def tool_call(name: str, **arguments) -> list[dict]:
    """Ответ фальшивой LLM с вызовом настоящего инструмента."""
    return [
        {
            "id": f"call_{name}",
            "type": "function",
            "function": {
                "name": name,
                "arguments": json.dumps(arguments, ensure_ascii=False),
            },
        }
    ]


def result(**changes) -> str:
    """Формирует итог Кодера по контракту CrewResult."""
    data = {
        "search_status": "found",
        "test_file": TEST_FILE,
        "test_cases": [
            {
                "name": "test_version",
                "method": "GET",
                "path": "/version",
                "expected_status": 200,
                "expected_fields": [
                    {"field": "version", "value": "0.2.0"},
                    {"field": "team", "value": "404"},
                ],
                "source": "main.py:3-4",
            }
        ],
        "linter_result": "замечаний нет",
        "note": "Тест проверяет GET /version.",
    }

    return json.dumps(data | changes, ensure_ascii=False)


RESEARCHER_FOUND = [
    tool_call("get_openapi_schema"),
    tool_call("read_file", path="main.py"),
    RESEARCH_NOTE,
]

RESEARCHER_NOT_FOUND = [
    tool_call("get_openapi_schema"),
    "статус поиска: не найдено",
]

NOT_FOUND = result(
    search_status="not_found",
    test_file="",
    test_cases=[],
    note="Эндпоинта нет в схеме.",
)


def coder_found(code: str = TEST_CODE) -> list:
    return [
        tool_call("write_generated", path=TEST_FILE, content=code),
        tool_call("run_linter", path=TEST_FILE),
        result(),
    ]


def printed(capsys) -> list[str]:
    return capsys.readouterr().out.splitlines()


def test_row1_found(workspace, fake_llms, capsys):
    researcher, coder = fake_llms(RESEARCHER_FOUND, coder_found())

    assert run_crew.main(TASK) == 0
    assert '"search_status": "found"' in capsys.readouterr().out
    assert (workspace / TEST_FILE).read_text(encoding="utf-8") == TEST_CODE

    assert researcher.answers == []
    assert coder.answers == []
    assert READ_MARK in str(researcher.calls)
    assert "total_findings" in str(coder.calls)


def test_row2_coder_skipped_write(workspace, fake_llms, capsys):
    researcher, coder = fake_llms(RESEARCHER_FOUND, [result()])

    assert run_crew.main(TASK) == 1
    assert f"Отказ кода: файла {TEST_FILE} нет на диске." in printed(capsys)
    assert list((workspace / "generated").iterdir()) == []
    assert researcher.answers == []
    assert coder.answers == []


def test_row3_not_found_without_file(workspace, fake_llms, capsys):
    researcher, coder = fake_llms(RESEARCHER_NOT_FOUND, [NOT_FOUND])

    assert run_crew.main(TASK) == 0
    assert (len(researcher.calls), len(coder.calls)) == (2, 1)
    assert list((workspace / "generated").iterdir()) == []


def test_row5_final_not_json(workspace, fake_llms, capsys):
    text = "тест записан"

    coder = fake_llms(
        RESEARCHER_FOUND,
        [*coder_found()[:2], text, text, text, text],
    )[1]

    assert run_crew.main(TASK) == 1
    assert (
        "Отказ формата: итог не удалось привести к контракту (ConverterError)."
        in printed(capsys)
    )
    assert len(coder.calls) == 6
    assert coder.answers == []
    assert (workspace / TEST_FILE).is_file()


def test_row6_model_failure(workspace, fake_llms, capsys):
    down = [
        ConnectionError("Failed to connect to OpenAI API: Connection error.")
        for _ in range(3)
    ]

    researcher, coder = fake_llms(down, [])

    assert run_crew.main(TASK) == 1

    lines = [line for line in printed(capsys) if line.startswith("Сбой запуска:")]

    assert lines
    assert "Failed to connect to OpenAI API: Connection error." in lines[0]
    assert len(researcher.calls) == 3
    assert coder.calls == []


def test_row4_linter_result_lies(workspace, fake_llms, capsys):
    wrong_order = TEST_CODE.replace(
        "from fastapi.testclient import TestClient\nfrom main import app\n",
        "from main import app\nfrom fastapi.testclient import TestClient\n",
    )

    coder = fake_llms(RESEARCHER_FOUND, coder_found(wrong_order))[1]

    assert run_crew.main(TASK) == 1
    assert "I001" in str(coder.calls)
    assert any(
        line.startswith("Отказ кода: linter_result") and "I001" in line
        for line in printed(capsys)
    )


def test_row7_not_found_with_test_cases(workspace, fake_llms, capsys):
    fake_llms(
        RESEARCHER_NOT_FOUND,
        [
            result(
                search_status="not_found",
                test_file="",
                note="Эндпоинта нет",
            )
        ],
    )

    assert run_crew.main(TASK) == 1
    assert "Отказ кода: search_status not_found, а test_cases не пуст." in printed(
        capsys
    )
