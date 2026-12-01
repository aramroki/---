# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Регрессия: /map отправляет BufferedInputFile, а не абстрактный InputFile."""

import asyncio
from typing import Any

from aiogram.types import BufferedInputFile

from stepsignal.bot import handlers
from stepsignal.i18n import Translator
from stepsignal.storage import SubscriptionView


class FakeMessage:
    """Фиктивное сообщение, запоминает отправленное фото."""

    def __init__(self) -> None:
        self.photo: Any = None
        self.caption: str | None = None

    async def answer_photo(
        self, photo: Any, caption: str | None = None, reply_markup: Any = None
    ) -> None:
        """Сохранить параметры отправки."""
        self.photo = photo
        self.caption = caption


def test_send_map_uses_buffered_input_file(monkeypatch: Any) -> None:
    """Карта отправляется конкретным классом BufferedInputFile."""
    monkeypatch.setattr(handlers, "render_subscription_map", lambda *a, **kw: b"PNG")
    subscription = SubscriptionView(1, "Село", 49.95, 80.0, 25)
    message = FakeMessage()
    t = Translator.load_all()["ru"]

    asyncio.run(handlers._send_map(message, 0, [subscription], t))  # type: ignore[arg-type]

    assert isinstance(message.photo, BufferedInputFile)
    assert "Село" in (message.caption or "")
