# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты очереди рассылки: лимит скорости, 429 и блокировка бота."""

import asyncio
from dataclasses import dataclass, field
from typing import Any

from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.methods import SendMessage

from stepsignal.bot.queue import BroadcastQueue, OutgoingMessage


@dataclass
class FakeBot:
    """Имитация Bot.send_message с одним возможным исключением."""

    error: Exception | None = None
    calls: list[tuple[int, str]] = field(default_factory=list)
    raised: bool = False

    async def send_message(self, chat_id: int, text: str) -> Any:
        """Записать вызов и, возможно, бросить ошибку Telegram."""
        self.calls.append((chat_id, text))
        if self.error is not None and not self.raised:
            self.raised = True
            raise self.error
        return None


@dataclass
class FakeRepo:
    """Имитация репозитория с учётом удалённых пользователей."""

    deleted: list[int] = field(default_factory=list)

    def delete_user(self, chat_id: int) -> None:
        """Записать факт удаления пользователя."""
        self.deleted.append(chat_id)


def _clock_and_sleep() -> tuple[Any, Any]:
    """Фиктивные часы: sleep просто увеличивает время, реальной паузы нет."""
    state = {"now": 0.0}

    def clock() -> float:
        return state["now"]

    async def sleep(delay: float) -> None:
        state["now"] += delay

    return clock, sleep


def test_rate_limit_spreads_messages() -> None:
    """Два сообщения при limite 2/с разносятся минимум на 0.5 с."""
    clock, sleep = _clock_and_sleep()
    bot = FakeBot()
    repo = FakeRepo()

    async def scenario() -> float:
        queue = BroadcastQueue(
            bot, repo, max_per_second=2, clock=clock, sleep=sleep  # type: ignore[arg-type]
        )
        await queue.enqueue(OutgoingMessage(1, "a"))
        await queue.enqueue(OutgoingMessage(2, "b"))
        await queue.start()
        await asyncio.wait_for(queue._queue.join(), timeout=1)
        await queue.stop()
        return clock()

    elapsed = asyncio.run(scenario())
    assert [chat_id for chat_id, _ in bot.calls] == [1, 2]
    assert elapsed >= 0.5


def test_retry_after() -> None:
    """Telegram 429 с retry_after=0 → повтор и успешная отправка."""
    clock, sleep = _clock_and_sleep()
    method = SendMessage(chat_id=1, text="a")
    error = TelegramRetryAfter(method, "Too Many Requests", 0)
    bot = FakeBot(error=error)
    repo = FakeRepo()

    async def scenario() -> None:
        queue = BroadcastQueue(
            bot, repo, max_per_second=30, clock=clock, sleep=sleep  # type: ignore[arg-type]
        )
        await queue.enqueue(OutgoingMessage(1, "a"))
        await queue.start()
        await asyncio.wait_for(queue._queue.join(), timeout=1)
        await queue.stop()

    asyncio.run(scenario())
    assert len(bot.calls) == 2
    assert repo.deleted == []


def test_blocked_user_is_deleted() -> None:
    """При блокировке бота удаляем данные пользователя и не повторяем."""
    clock, sleep = _clock_and_sleep()
    method = SendMessage(chat_id=7, text="a")
    bot = FakeBot(error=TelegramForbiddenError(method, "Forbidden"))
    repo = FakeRepo()

    async def scenario() -> None:
        queue = BroadcastQueue(
            bot, repo, max_per_second=30, clock=clock, sleep=sleep  # type: ignore[arg-type]
        )
        await queue.enqueue(OutgoingMessage(7, "a"))
        await queue.start()
        await asyncio.wait_for(queue._queue.join(), timeout=1)
        await queue.stop()

    asyncio.run(scenario())
    assert len(bot.calls) == 1
    assert repo.deleted == [7]
