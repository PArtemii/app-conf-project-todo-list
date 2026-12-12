import pytest

from ai.llm_errors import advice


@pytest.mark.parametrize(
    ("message", "provider", "expected"),
    [
        (
            "Failed to connect to OpenAI API: Connection error.",
            "ollama",
            "Локальная модель недоступна:",
        ),
        (
            "Failed to connect to OpenAI API: Request timed out.",
            "ollama",
            "Модель не ответила",
        ),
        (
            "Failed to connect to OpenAI API: Connection error.",
            "qwen_api",
            "Облачный провайдер недоступен:",
        ),
        (
            "Failed to connect to OpenAI API: Request timed out.",
            "qwen_api",
            "Модель не ответила",
        ),
        (
            "Error code: 429",
            "qwen_api",
            "Лимит облачного провайдера",
        ),
    ],
)
def test_llm_error_advice(message, provider, expected):
    result = advice(RuntimeError(message), provider)

    assert result is not None
    assert result.startswith(expected)


def test_advice_checks_exception_cause():
    error = RuntimeError("Task execution failed")
    error.__cause__ = ConnectionError("Connection error")

    result = advice(error, "ollama")

    assert result is not None
    assert result.startswith("Локальная модель недоступна:")


def test_unknown_error_has_no_advice():
    assert advice(RuntimeError("Unknown error"), "ollama") is None


def test_timeout_has_priority_over_connection_error():
    error = RuntimeError("Connection error: Request timed out.")

    result = advice(error, "ollama")

    assert result is not None
    assert result.startswith("Модель не ответила")
