# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Один процесс: Telegram-бот + Mini App (общая SQLite на Fly)."""

from stepsignal.bot.main import main

if __name__ == "__main__":
    raise SystemExit(main(start_web=True))
