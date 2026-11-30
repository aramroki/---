# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Передача зависимостей (репозиторий, переводы, настройки) в хендлеры."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from stepsignal.config import Settings
from stepsignal.i18n.translator import Translator
from stepsignal.storage.repository import Repository


class DependenciesMiddleware(BaseMiddleware):
    """Добавляет repo/translators/settings в контекст каждого апдейта."""

    def __init__(
        self,
        repo: Repository,
        translators: Mapping[str, Translator],
        settings: Settings,
    ) -> None:
        self.repo = repo
        self.translators = dict(translators)
        self.settings = settings

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        """Положить зависимости в data и передать управление дальше."""
        data["repo"] = self.repo
        data["translators"] = self.translators
        data["settings"] = self.settings
        return await handler(event, data)
