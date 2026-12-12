"""Проверка настроек повторов, таймаута и обработки сбоев LLM."""

import pytest
from pydantic import SecretStr

from ai import llm_factory, run_crew

TASK = [
    "python -m ai generate-tests",
    "Нужен тест: GET /version отвечает 200, в ответе version и team",
]


@pytest.mark.parametrize("provider", ["ollama", "qwen_api"])
def test_get_llm_takes_retries_and_timeout_from_settings(monkeypatch, provider):
    monkeypatch.setattr(llm_factory.settings, "llm_provider", provider)
    monkeypatch.setattr(llm_factory.settings, "qwen_model", "qwen-plus")
    monkeypatch.setattr(
        llm_factory.settings,
        "qwen_api_key",
        SecretStr("test-key"),
    )
    monkeypatch.setattr(llm_factory.settings, "llm_max_retries", 3)
    monkeypatch.setattr(llm_factory.settings, "llm_timeout_s", 120)

    llm = llm_factory.get_llm()

    assert (llm.max_retries, llm.timeout) == (3, 120)


def test_model_down_prints_advice(workspace, fake_llms, capsys, monkeypatch):
    monkeypatch.setattr(run_crew.settings, "llm_provider", "ollama")

    down = [
        ConnectionError("Failed to connect to OpenAI API: Connection error.")
        for _ in range(3)
    ]

    researcher, coder = fake_llms(down, [])

    assert run_crew.main(TASK) == 1

    lines = capsys.readouterr().out.splitlines()

    assert any(line.startswith("Сбой запуска:") for line in lines)

    assert any(line.startswith("Локальная модель недоступна:") for line in lines)

    assert len(researcher.calls) == 3
    assert coder.calls == []
