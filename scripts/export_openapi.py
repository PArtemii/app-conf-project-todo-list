"""Экспорт схемы OpenAPI в docs/openapi.json.

Запуск из корня репозитория:
poetry run python scripts/export_openapi.py

Для импорта приложения требуется DATABASE_URL.
Подключение к базе данных не выполняется.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from main import app


def main() -> None:
    target = ROOT / "docs" / "openapi.json"
    target.parent.mkdir(exist_ok=True)

    text = json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n"
    target.write_text(text, encoding="utf-8", newline="\n")

    print(f"{target.relative_to(ROOT).as_posix()}: {len(text.encode())} bytes")


if __name__ == "__main__":
    main()
