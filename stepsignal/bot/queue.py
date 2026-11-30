# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Очередь рассылки с ограничением скорости и обработкой 429/блокировок.

Лимиты Telegram (проверено в официальном FAQ): около 30 сообщений/с на бота,
не больше 1 сообщения/с в чат и 20 сообщений/мин в группе.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from contextlib import suppress
from dataclasses import dataclass

from aiogram import Bot
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramForbiddenError,
    TelegramNotFound,
    TelegramRetryAfter,
)

from stepsignal.monitoring import Monitor
from stepsignal.storage import Repository

LOG = logging.getLogger(__name__)


@dataclass(frozen=True)
class OutgoingMessage:
    """Одно сообщение в очереди рассылки."""

    chat_id: int
    text: str


class BroadcastQueue:
    """Фоновая очередь с rate limit и удалением заблокировавших пользователей."""

    def __init__(
        self,
        bot: Bot,
        repo: Repository,
        *,
        max_per_second: float = 30.0,
        max_size: int = 10_000,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        monitor: Monitor | None = None,
    ) -> None:
        if max_per_second <= 0:
            raise ValueError("max_per_second должен быть больше нуля")
        self._bot = bot
        self._repo = repo
        self._interval = 1.0 / max_per_second
        self._queue: asyncio.Queue[OutgoingMessage] = asyncio.Queue(maxsize=max_size)
        self._clock = clock
        self._sleep = sleep
        self._next_slot = 0.0
        self._monitor = monitor
        self._task: asyncio.Task[None] | None = None

    async def enqueue(self, message: OutgoingMessage) -> bool:
        """Добавить сообщение в очередь; False, если очередь переполнена."""
        try:
            self._queue.put_nowait(message)
            return True
        except asyncio.QueueFull:
            LOG.warning("Очередь рассылки переполнена, сообщение пропущено")
            return False

    async def start(self) -> None:
        """Запустить фонового работника."""
        if self._task is None:
            self._task = asyncio.create_task(self._worker(), name="broadcast-queue")

    async def stop(self) -> None:
        """Остановить работника."""
        if self._task is not None:
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    async def _rate_limit(self) -> None:
        """Выдержать интервал между отправками (общий для бота)."""
        now = self._clock()
        wait = max(0.0, self._next_slot - now)
        if wait:
            await self._sleep(wait)
        start = max(now + wait, self._next_slot)
        self._next_slot = start + self._interval

    async def _worker(self) -> None:
        """Бесконечно разбирать очередь и отправлять сообщения."""
        while True:
            message = await self._queue.get()
            try:
                await self._rate_limit()
                await self._send(message)
            finally:
                self._queue.task_done()

    async def _send(self, message: OutgoingMessage) -> None:
        """Отправить одно сообщение, обработав 429 и блокировку бота."""
        for attempt in range(1, 4):
            try:
                await self._bot.send_message(
                    chat_id=message.chat_id, text=message.text
                )
                if self._monitor:
                    self._monitor.inc("messages_sent")
                return
            except TelegramRetryAfter as exc:
                delay = float(getattr(exc, "retry_after", 1)) + 1.0
                if self._monitor:
                    self._monitor.inc("retries")
                LOG.warning(
                    "Telegram 429, повтор %s/3 через %.1f с", attempt, delay
                )
                await self._sleep(delay)
            except (TelegramForbiddenError, TelegramNotFound):
                if self._monitor:
                    self._monitor.inc("blocked_users")
                LOG.info("Бот недоступен пользователю, удаляем его данные")
                self._repo.delete_user(message.chat_id)
                return
            except TelegramAPIError as exc:
                if self._monitor:
                    self._monitor.inc("api_errors")
                LOG.warning("Ошибка Telegram: %s", type(exc).__name__)
                return
        LOG.warning("Сообщение не отправлено после 3 попыток")
