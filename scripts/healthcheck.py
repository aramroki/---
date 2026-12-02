# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Простая проверка здоровья окружения (без чтения секретов)."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from urllib.request import urlopen

from stepsignal.config import PROJECT_ROOT


def check_health(
    root: Path, log_file: Path | None = None, *, web: bool = False
) -> tuple[bool, list[str]]:
    """Проверить наличие конфигурации и баз; вернуть итог и список проверок."""
    checks: list[str] = []
    healthy = True

    def require(condition: bool, message: str) -> None:
        nonlocal healthy
        checks.append(("OK: " if condition else "FAIL: ") + message)
        if not condition:
            healthy = False

    configured = (root / ".env").exists() or bool(os.getenv("BOT_TOKEN"))
    require(configured, "конфигурация задана (.env или переменная BOT_TOKEN)")
    require((root / "data" / "settlements.sqlite").exists(), "база пунктов построена")
    require((root / "data" / "stepsignal.sqlite").exists(), "база пользователей создана")

    if web:
        try:
            with urlopen("http://127.0.0.1:8080/health", timeout=3) as response:
                payload = json.loads(response.read().decode("utf-8"))
            require(payload.get("ok") is True, "Mini App отвечает на /health")
        except Exception:  # noqa: BLE001
            require(False, "Mini App не отвечает на 127.0.0.1:8080")

    if log_file is not None and log_file.exists():
        tail = log_file.read_text(encoding="utf-8", errors="replace").splitlines()[-50:]
        critical = [line for line in tail if "CRITICAL" in line]
        require(not critical, "в последних 50 строках лога нет CRITICAL")
    return healthy, checks


def main() -> int:
    """Точка входа CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=PROJECT_ROOT, help="корень проекта"
    )
    parser.add_argument(
        "--log",
        type=Path,
        default=None,
        help="путь к лог-файлу (по умолчанию из LOG_FILE)",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="проверить локальный Mini App на порту 8080",
    )
    args = parser.parse_args()

    log_file = args.log
    if log_file is None and os.getenv("LOG_FILE"):
        log_file = args.root / os.getenv("LOG_FILE", "")

    healthy, checks = check_health(args.root, log_file, web=args.web)
    for line in checks:
        print(line)
    return 0 if healthy else 1


if __name__ == "__main__":
    raise SystemExit(main())
