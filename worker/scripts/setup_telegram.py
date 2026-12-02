# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Настроить webhook, Menubutton и команды после деплоя Worker."""

from __future__ import annotations

import os
from pathlib import Path

import httpx
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
WORKER_URL = "https://divine-grass-5d04zeryon.aramrokofficial.workers.dev"
COMMANDS = (
    ("start", "Начать / Бастау"),
    ("search", "Найти место / Іздеу"),
    ("map", "Карта подписок / Жазылым картасы"),
    ("my", "Мои подписки / Менің жазылымдарым"),
    ("coords", "Координаты / Координаттар"),
    ("lang", "Язык / Тіл"),
    ("help", "Помощь / Көмек"),
    ("about", "О проекте / Жоба туралы"),
    ("stats", "Точность / Дәлдік"),
    ("stop", "Удалить данные / Деректерді жою"),
)


def call(method: str, payload: dict[str, object]) -> None:
    """Вызвать метод Bot API и проверить ответ."""
    token = dotenv_values(ROOT / ".env").get("BOT_TOKEN", "")
    response = httpx.post(
        f"https://api.telegram.org/bot{token}/{method}", json=payload, timeout=30
    )
    data = response.json()
    if not data.get("ok"):
        raise SystemExit(f"{method}: {data.get('description')}")
    print(f"OK: {method}")


def main() -> None:
    """Выполнить первичную настройку бота."""
    secret = os.getenv("WEBHOOK_SECRET", "")
    if not secret:
        raise SystemExit("WEBHOOK_SECRET не задан в окружении")

    call("setWebhook", {"url": f"{WORKER_URL}/webhook/{secret}"})
    call(
        "setChatMenuButton",
        {
            "menu_button": {
                "type": "web_app",
                "text": "СтепьСигнал",
                "web_app": {"url": f"{WORKER_URL}/"},
            }
        },
    )
    for language in ("ru", "kk"):
        call(
            "setMyCommands",
            {
                "language_code": language,
                "commands": [
                    {"command": command, "description": description}
                    for command, description in COMMANDS
                ],
            },
        )


if __name__ == "__main__":
    main()
