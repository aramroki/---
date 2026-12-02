# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""FastAPI-приложение Telegram Mini App: карта подписок пользователя."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse

from stepsignal.config import Settings
from stepsignal.miniapp.auth import validate_init_data
from stepsignal.storage import Repository

STATIC_DIR = Path(__file__).resolve().parent / "static"
_STATE: dict[str, Any] = {}

app = FastAPI(title="StepSignal Mini App", docs_url=None, redoc_url=None)


def configure(settings: Settings, repo: Repository) -> None:
    """Передать уже созданные настройки и репозиторий (для run_all и тестов)."""
    _STATE["settings"] = settings
    _STATE["repo"] = repo


def _settings() -> Settings:
    """Настройки приложения."""
    if "settings" not in _STATE:
        _STATE["settings"] = Settings.from_env(require_bot_token=False)
    return _STATE["settings"]


def _repo() -> Repository:
    """Репозиторий пользователей и подписок."""
    if "repo" not in _STATE:
        _STATE["repo"] = Repository.from_url(_settings().database_url)
    return _STATE["repo"]


def _user(init_data: str | None) -> Mapping[str, object]:
    """Проверить initData Telegram и вернуть данные пользователя."""
    if not init_data:
        raise HTTPException(status_code=401, detail="Нет initData")
    try:
        return validate_init_data(init_data, _settings().bot_token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@app.get("/health")
async def health() -> dict[str, bool]:
    """Простая проверка, что веб-сервер жив."""
    return {"ok": True}


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    """Отдать страницу-mini app."""
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/api/subscriptions")
async def subscriptions(
    x_telegram_init_data: str | None = Header(default=None),
) -> dict[str, object]:
    """Подписки пользователя для карты."""
    user = _user(x_telegram_init_data)
    items = _repo().list_subscriptions(int(user["id"]))
    return {
        "language": user.get("language_code", "ru"),
        "subscriptions": [
            {
                "id": item.id,
                "name": item.name,
                "lat": item.lat,
                "lon": item.lon,
                "radius_km": item.radius_km,
            }
            for item in items
        ],
    }


@app.post("/api/subscriptions/{subscription_id}/delete")
async def delete_subscription(
    subscription_id: int,
    x_telegram_init_data: str | None = Header(default=None),
) -> dict[str, bool]:
    """Удалить подписку из Mini App."""
    user = _user(x_telegram_init_data)
    return {"ok": _repo().delete_subscription(int(user["id"]), subscription_id)}
