# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты Mini App: подпись initData и API карты подписок."""

import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from stepsignal.config import Settings
from stepsignal.miniapp import app, configure
from stepsignal.miniapp.auth import sign_init_data, validate_init_data
from stepsignal.storage import SubscriptionView

TOKEN = "TEST_MINIAPP_TOKEN"


class FakeRepo:
    """Фиктивный репозиторий для API."""

    def __init__(self) -> None:
        self.items = [SubscriptionView(7, "Село", 49.95, 80.0, 25, 42)]
        self.deleted: list[int] = []

    def list_subscriptions(self, chat_id: int) -> list[SubscriptionView]:
        """Подписки пользователя."""
        return self.items if chat_id == 42 else []

    def delete_subscription(self, chat_id: int, subscription_id: int) -> bool:
        """Записать удаление."""
        self.deleted.append(subscription_id)
        return True


def _init_data(*, language: str = "ru", delta: int = 0) -> str:
    """Подписанные initData для теста."""
    return sign_init_data(
        {
            "auth_date": str(int(time.time()) + delta),
            "user": json.dumps({"id": 42, "first_name": "Amir", "language_code": language}),
        },
        TOKEN,
    )


def _settings() -> Settings:
    """Тестовые настройки."""
    return Settings(
        bot_token=TOKEN,
        database_url="sqlite:///:memory:",
        settlements_db=Path("data/settlements.sqlite"),
    )


def test_validate_init_data() -> None:
    """Правильная подпись проходит, неправильная — нет."""
    data = validate_init_data(_init_data(), TOKEN)
    assert data["id"] == 42
    assert data["language_code"] == "ru"

    with pytest.raises(ValueError):
        validate_init_data(_init_data() + "&x=1", TOKEN)
    with pytest.raises(ValueError):
        validate_init_data(_init_data(delta=-90000), TOKEN)


def test_api_subscriptions_and_delete() -> None:
    """API отдаёт подписки и удаляет их по initData."""
    repo = FakeRepo()
    configure(_settings(), repo)  # type: ignore[arg-type]
    client = TestClient(app)
    headers = {"X-Telegram-Init-Data": _init_data(language="kk")}

    assert client.get("/health").json() == {"ok": True}
    assert "leaflet" in client.get("/").text.lower()

    response = client.get("/api/subscriptions", headers=headers)
    assert response.status_code == 200
    payload = response.json()
    assert payload["language"] == "kk"
    assert payload["subscriptions"][0]["name"] == "Село"
    assert payload["subscriptions"][0]["radius_km"] == 25

    deleted = client.post("/api/subscriptions/7/delete", headers=headers)
    assert deleted.json() == {"ok": True}
    assert repo.deleted == [7]


def test_api_rejects_missing_init_data() -> None:
    """Без initData API не отдаёт данные пользователя."""
    configure(_settings(), FakeRepo())  # type: ignore[arg-type]
    client = TestClient(app)
    assert client.get("/api/subscriptions").status_code == 401
