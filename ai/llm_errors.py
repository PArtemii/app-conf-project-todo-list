"""Рекомендации человеку при сбоях вызова LLM."""


def error_text(exc: BaseException) -> str:
    """Собирает сообщения исключения и его причин."""
    parts = []
    visited = set()
    current: BaseException | None = exc

    while current is not None and id(current) not in visited:
        visited.add(id(current))
        parts.append(f"{type(current).__name__}: {current}")
        current = current.__cause__ or current.__context__

    return " ".join(parts).lower()


def advice(exc: BaseException, provider: str) -> str | None:
    """Возвращает рекомендацию по типу ошибки и провайдеру."""
    message = error_text(exc)

    if "timed out" in message or "timeout" in message:
        return (
            "Модель не ответила за отведённое время. "
            "Проверьте нагрузку на систему и повторите запуск позже."
        )

    if provider == "qwen_api" and ("429" in message or "rate limit" in message):
        return (
            "Лимит облачного провайдера исчерпан. "
            "Повторите запрос позже или проверьте квоту."
        )

    if provider == "qwen_api" and "qwen_api_key" in message:
        return (
            "Облачный провайдер недоступен: проверьте QWEN_API_KEY "
            "в файле .env или выберите LLM_PROVIDER=ollama."
        )

    if (
        "connection error" in message
        or "connectionerror" in message
        or "connection refused" in message
        or "failed to connect" in message
    ):
        if provider == "ollama":
            return (
                "Локальная модель недоступна: проверьте, запущена ли "
                "Ollama и доступен ли сервер по адресу из OLLAMA_BASE_URL."
            )

        if provider == "qwen_api":
            return (
                "Облачный провайдер недоступен: проверьте подключение "
                "к сети и адрес QWEN_BASE_URL."
            )

    return None
