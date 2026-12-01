# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Вспомогательные функции бота: разбор ввода, язык, безопасная отправка."""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Mapping
from typing import Any

from aiogram.exceptions import TelegramAPIError, TelegramRetryAfter

from stepsignal.config import Settings
from stepsignal.i18n.translator import Translator
from stepsignal.storage.repository import Repository

LOG = logging.getLogger(__name__)
_SPLIT = re.compile(r"[\s,;]+")


def parse_coordinates(text: str) -> tuple[float, float] | None:
    """Разобрать «широта долгота» (разделитель — пробел, запятая или ;)."""
    parts = [part for part in _SPLIT.split(text.strip()) if part]
    if len(parts) != 2:
        return None
    try:
        lat, lon = float(parts[0]), float(parts[1])
    except ValueError:
        return None
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return None
    return lat, lon


def parse_radius(text: str, settings: Settings) -> int | None:
    """Разобрать радиус и проверить лимиты."""
    value = text.strip()
    if not value.isdigit():
        return None
    radius = int(value)
    if not settings.min_radius_km <= radius <= settings.max_radius_km:
        return None
    return radius


def can_add_subscription(repo: Repository, chat_id: int, settings: Settings) -> bool:
    """Не разрешать больше settings.max_subscriptions подписок."""
    return len(repo.list_subscriptions(chat_id)) < settings.max_subscriptions


def translator_for(
    repo: Repository,
    chat_id: int,
    translators: Mapping[str, Translator],
) -> Translator:
    """Вернуть переводчик на язык пользователя (по умолчанию ru)."""
    language = repo.get_language(chat_id) or "ru"
    return translators.get(language, translators["ru"])


async def answer(target: Any, text: str, **kwargs: Any) -> None:
    """Отправить сообщение с повтором при 429 и без утечки токена в логи."""
    for attempt in range(3):
        try:
            await target.answer(text, **kwargs)
            return
        except TelegramRetryAfter as exc:
            delay = float(getattr(exc, "retry_after", 1)) + 1
            LOG.warning("Лимит Telegram, повтор через %.1f с (попытка %s)", delay, attempt + 1)
            await asyncio.sleep(delay)
        except TelegramAPIError as exc:
            LOG.warning("Ошибка отправки Telegram: %s", type(exc).__name__)
            return
    LOG.warning("Не удалось отправить сообщение после 3 попыток")
