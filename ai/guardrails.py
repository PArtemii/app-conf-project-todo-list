"""Проверки достоверности результата Crew."""

import json
import subprocess
from pathlib import Path

SAYS_CLEAN = ("нет", "замечаний нет", "all checks passed!")
RUFF_TIMEOUT_S = 30



def ruff_rules(target: Path, root: Path) -> list[str] | None:
    """Возвращает коды замечаний Ruff или None при сбое."""
    try:
        from ruff import find_ruff_bin

        cmd = [
            find_ruff_bin(),
            "check",
            "--isolated",
            "--no-cache",
            "--no-fix",
            "--output-format=json",
            "--",
            target.relative_to(root).as_posix(),
        ]
        done = subprocess.run(
            cmd,
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=RUFF_TIMEOUT_S,
            check=False,
        )
    except (ImportError, OSError, subprocess.TimeoutExpired):
        return None

    if done.returncode not in (0, 1):
        return None

    try:
        findings = json.loads(done.stdout)
    except ValueError:
        return None

    return sorted({item["code"] for item in findings if item.get("code")})



def linter_problems(result, root: Path) -> list[str]:
    """Сравнивает linter_result с фактическим результатом Ruff."""
    if not result.test_file:
        return []

    target = Path(root) / result.test_file

    if not target.is_file():
        return []

    rules = ruff_rules(target, Path(root))

    if rules is None:
        return ["linter_result не проверен: ruff не запустился"]

    says_clean = result.linter_result.strip().lower().rstrip(".") in SAYS_CLEAN

    if rules and says_clean:
        return [
            (
                f"linter_result «{result.linter_result}», "
                f"а ruff нашёл {', '.join(rules)} "
                f"в {result.test_file}"
            )
        ]

    if not rules and not says_clean:
        return [
            (
                f"linter_result «{result.linter_result}», "
                f"а ruff не нашёл замечаний в {result.test_file}"
            )
        ]

    return []


def not_found_problems(result) -> list[str]:
    """Проверяет согласованность search_status и test_cases."""
    if result.search_status == "not_found" and result.test_cases:
        return ["search_status not_found, а test_cases не пуст"]

    return []
