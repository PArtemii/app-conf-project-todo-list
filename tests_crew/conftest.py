"""Тесты Crew на фальшивой LLM: окружение, сторож сети, фальшивая LLM и фикстуры.

Каркас практики 6. Копируется в репозиторий помощника:

    mkdir -p tests_crew
    cp <клон курса>/templates/pytest_llm_mock.py tests_crew/conftest.py

Тесты Crew загружают CrewAI, поэтому лежат в отдельном каталоге и запускаются своей
командой; tests/ и test_tests_do_not_import_crewai не меняются:

    python -m pytest -q              # testpaths = tests: сюда этот каталог не входит
    python -m pytest tests_crew -q   # CrewAI загружается только в этом процессе

Что готово (правило курса, docs/reliability.md, раздел 2):
- Crew и Tools настоящие. Подменяются только модель (ai.run_crew.get_llm), схема
  (ai.run_crew.fetch_schema и ai.tools.openapi_client.fetch_schema), корень помощника
  (ai.tools.generated_files.ASSISTANT_ROOT -> tmp_path) и бэкенд (AI_REPO_ROOT ->
  временный каталог с main.py).
- Переменные окружения до импорта CrewAI: без них Crew обращается к PyPI (проверка
  новой версии) и отправляет телеметрию, а сторож сети роняет тест.
- Сторож сети: любое подключение по TCP/UDP к чужому адресу отклоняется и
  записывается; после каждого теста фикстура no_network проверяет, что попыток не было.
  На Windows asyncio сам соединяется с 127.0.0.1 через socket.socketpair(): такие
  подключения к слушающим сокетам этого же процесса разрешены.
- FakeToolCallingLLM — подкласс BaseLLM с очередью ответов: каждый вызов call отдаёт
  следующий. Ответ — вызов Tool (список в формате OpenAI, его строит tool_call в файле
  теста), итог задачи (строка) или исключение (сбой модели). supports_function_calling()
  возвращает True, как у настоящей crewai.LLM для ollama/ и openai/: помощник идёт по
  ветке вызова функций.
- FakeLLM — то же для ответов текстом ReAct («Action: …», «Final Answer: …»); в курсе —
  по выбору («Закончили раньше?»).

Что пишет команда: файлы tests_crew/test_*.py — по строке на каждую строку раздела 2
docs/reliability.md. Фикстура workspace берёт схему и файлы бэкенда из констант SCHEMA и
BACKEND_FILES файла теста, а если их там нет — из DEFAULT_SCHEMA и DEFAULT_BACKEND_FILES
ниже (бэкенд с GET /version). Модель тест не проверяет: фальшивая LLM отвечает ровно тем,
что ей задали.

Факты версии курса crewai==1.15.22, на которые опирается файл:
- без supports_function_calling() разбор итога падает ConverterError, не вызвав LLM;
- CrewAI передаёт в call from_task, from_agent, response_model: нужен **kwargs;
- CrewAI дописывает и очищает тот же список messages после вызова: в calls — копия;
- исключение из call или пустая очередь: агент повторяет задачу ещё 2 раза
  (max_retry_limit), всего 3 вызова, затем «Сбой запуска: RuntimeError: Task execution
  failed: …». TimeoutError из call — «Crew не уложилась…» без повтора. Настоящий таймаут
  модели — ConnectionError("Failed to connect to OpenAI API: Request timed out.");
- итог не JSON: конвертер ещё 3 раза вызывает ту же LLM — нужны ответы и на эти вызовы;
- calculate_usage_metrics() фальшивую LLM не считает: «вызовов LLM: 0» — норма, число
  вызовов — len(llm.calls);
- DeprecationWarning CrewAI — норма; filterwarnings = error для этих тестов не подходит.
"""

import copy
import os
import socket
import tempfile
from pathlib import Path

import pytest

# До импорта ai.config (как в tests/conftest.py): модульный settings требует AI_REPO_ROOT.
os.environ.setdefault("AI_REPO_ROOT", tempfile.gettempdir())
os.environ["CREWAI_TRACING_ENABLED"] = "false"
os.environ["CREWAI_DISABLE_TELEMETRY"] = (
    "true"  # иначе в запусках дольше 5 с — подключения к сборщику телеметрии
)
os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["CREWAI_DISABLE_VERSION_CHECK"] = (
    "true"  # иначе verbose-Crew спрашивает PyPI о новой версии
)

# Сторож сети: подключение к чужому адресу записывается и отклоняется.
CONNECT_ATTEMPTS: list = []
OWN_LISTENERS: set = (
    set()
)  # слушающие сокеты этого процесса: на Windows их создаёт socket.socketpair()
_real_connect = socket.socket.connect
_real_connect_ex = socket.socket.connect_ex
_real_listen = socket.socket.listen


def _listen(self, *args):
    _real_listen(self, *args)
    OWN_LISTENERS.add(tuple(self.getsockname()[:2]))


def _foreign(self, address) -> bool:
    return (
        self.family in (socket.AF_INET, socket.AF_INET6)
        and tuple(address[:2]) not in OWN_LISTENERS
    )


def _guard_connect(self, address):
    if _foreign(self, address):
        CONNECT_ATTEMPTS.append(address)
        raise ConnectionRefusedError(f"сеть в тестах Crew запрещена: {address}")
    return _real_connect(self, address)


def _guard_connect_ex(self, address):
    if _foreign(self, address):
        CONNECT_ATTEMPTS.append(address)
        return 111  # ECONNREFUSED
    return _real_connect_ex(self, address)


socket.socket.listen = _listen
socket.socket.connect = _guard_connect
socket.socket.connect_ex = _guard_connect_ex

from crewai.llms.base_llm import BaseLLM
from pydantic import Field

from ai import run_crew
from ai.tools import generated_files, openapi_client

DEFAULT_SCHEMA = {
    "openapi": "3.1.0",
    "paths": {"/version": {"get": {"responses": {"200": {}}}}},
}
DEFAULT_BACKEND_FILES = {
    "main.py": (
        "from fastapi import FastAPI\n\n"
        'APP_VERSION = "1.0.0"\n'
        "app = FastAPI()\n\n\n"
        '@app.get("/version")\n'
        "def version():\n"
        '    return {"version": APP_VERSION}\n'
    ),
}


class FakeLLM(BaseLLM):
    """Фальшивая LLM с ответами текстом ReAct: «Action: …» / «Action Input: {…}» или «Final Answer: …»."""

    answers: list = Field(
        default_factory=list
    )  # очередь ответов: строка, вызов Tool или исключение
    calls: list = Field(
        default_factory=list
    )  # что CrewAI передал в каждый вызов: для проверок теста

    def call(
        self,
        messages,
        tools=None,
        callbacks=None,
        available_functions=None,
        from_task=None,
        from_agent=None,
        response_model=None,
        **kwargs,
    ):
        # копия: CrewAI дописывает и очищает тот же список сообщений после вызова
        self.calls.append(
            {
                "messages": copy.deepcopy(messages),
                "tools": tools,
                "response_model": response_model,
            }
        )
        if not self.answers:
            raise AssertionError(
                f"FakeLLM {self.model}: ответы закончились на вызове {len(self.calls)}"
            )
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):  # сбой модели: исключение вместо ответа
            raise answer
        return answer

    def supports_function_calling(self) -> bool:
        # В crewai 1.15.22 у BaseLLM этого метода нет, а конвертер итога вызывает его
        # без проверки: без метода разбор итога падает ConverterError, не вызвав LLM.
        return False


class FakeToolCallingLLM(FakeLLM):
    """Фальшивая LLM с вызовом функций: ответ-вызов Tool — список словарей в формате OpenAI."""

    def supports_function_calling(self) -> bool:
        return True  # как у настоящей crewai.LLM версии курса для ollama/ и openai/


@pytest.fixture(autouse=True)
def no_network():
    """После каждого теста: ни одной попытки подключения к чужому адресу."""
    before = len(CONNECT_ATTEMPTS)
    yield
    assert CONNECT_ATTEMPTS[before:] == [], (
        f"тест пытался выйти в сеть: {CONNECT_ATTEMPTS[before:]}"
    )


@pytest.fixture
def workspace(tmp_path, monkeypatch, request) -> Path:
    """Временные бэкенд и корень помощника; схема подменена в обоих местах. Возвращает корень помощника."""
    schema = getattr(request.module, "SCHEMA", DEFAULT_SCHEMA)
    backend_files = getattr(request.module, "BACKEND_FILES", DEFAULT_BACKEND_FILES)
    backend = tmp_path / "backend"
    for name, text in backend_files.items():
        (backend / name).parent.mkdir(parents=True, exist_ok=True)
        (backend / name).write_text(text, encoding="utf-8")
    root = tmp_path / "assistant"
    (root / "generated").mkdir(parents=True)
    monkeypatch.setenv(
        "AI_REPO_ROOT", str(backend)
    )  # AISettings() внутри crewai_tools()
    monkeypatch.setattr(
        generated_files, "ASSISTANT_ROOT", root
    )  # write_generated и check_result
    monkeypatch.setattr(
        run_crew, "fetch_schema", lambda s: (schema, None)
    )  # предпроверка в main()
    monkeypatch.setattr(
        openapi_client, "fetch_schema", lambda s, transport=None: (schema, None)
    )  # Tool схемы
    return root


@pytest.fixture
def fake_llms(monkeypatch):
    """fake_llms(ответы Исследователя, ответы Кодера, …) -> список фальшивых LLM в том же порядке.

    get_llm() в ai.run_crew отдаёт их по очереди: агенты в build_crew() берут модель
    в порядке объявления. Третий агент — третий список. react=True — ответы текстом ReAct.
    """

    def install(*scripts, react=False):
        cls = FakeLLM if react else FakeToolCallingLLM
        made = [
            cls(model=f"fake-{number}", answers=list(script))
            for number, script in enumerate(scripts)
        ]
        queue = list(made)
        monkeypatch.setattr(run_crew, "get_llm", lambda: queue.pop(0))
        return made

    return install


def pytest_terminal_summary(terminalreporter):
    terminalreporter.write_line(
        f"попыток сетевого подключения: {len(CONNECT_ATTEMPTS)} {CONNECT_ATTEMPTS[:5]}"
    )
