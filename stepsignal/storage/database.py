# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Создание движка SQLAlchemy и таблиц (SQLite сейчас, PostgreSQL позже)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import sessionmaker

from stepsignal.storage.models import Base


def create_database_engine(database_url: str) -> Engine:
    """Создать движок; для SQLite разрешить общий доступ из потоков бота."""
    if database_url.startswith("sqlite:"):
        path_part = database_url.split("///", 1)[-1]
        path = Path(path_part)
        path.parent.mkdir(parents=True, exist_ok=True)
        return create_engine(
            database_url, connect_args={"check_same_thread": False}, future=True
        )
    return create_engine(database_url, future=True)


def create_session_factory(engine: Engine) -> sessionmaker:
    """Фабрика сессий SQLAlchemy."""
    return sessionmaker(bind=engine, expire_on_commit=False, future=True)


def init_database(engine: Engine) -> None:
    """Создать таблицы, если их ещё нет."""
    Base.metadata.create_all(engine)
