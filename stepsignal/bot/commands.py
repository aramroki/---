# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Список команд для синей кнопки Menu в Telegram."""

from __future__ import annotations

from aiogram.types import BotCommand

from stepsignal.i18n.translator import Translator

COMMAND_KEYS: tuple[tuple[str, str], ...] = (
    ("start", "cmd_start_desc"),
    ("search", "cmd_search_desc"),
    ("map", "cmd_map_desc"),
    ("my", "cmd_my_desc"),
    ("coords", "cmd_coords_desc"),
    ("lang", "cmd_lang_desc"),
    ("help", "cmd_help_desc"),
    ("about", "cmd_about_desc"),
    ("stats", "cmd_stats_desc"),
    ("stop", "cmd_stop_desc"),
)


def bot_commands(t: Translator) -> list[BotCommand]:
    """Собрать BotCommand для заданного языка."""
    return [
        BotCommand(command=command, description=t(description_key))
        for command, description_key in COMMAND_KEYS
    ]
