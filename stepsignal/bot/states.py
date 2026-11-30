# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Состояния конечного автомата для выбора места и радиуса."""

from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class BotStates(StatesGroup):
    """Шаги диалога подписки."""

    waiting_search = State()
    waiting_coords = State()
    waiting_radius = State()
    waiting_custom_radius = State()
