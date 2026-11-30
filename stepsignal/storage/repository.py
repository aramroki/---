# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Репозиторий пользователей и подписок (SQLite/PostgreSQL через SQLAlchemy)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from stepsignal.storage.database import (
    create_database_engine,
    create_session_factory,
    init_database,
)
from stepsignal.storage.models import Alert, Subscription, User


@dataclass(frozen=True)
class SubscriptionView:
    """Безопасная копия подписки без ORM-объекта."""

    id: int
    name: str
    lat: float
    lon: float
    radius_km: int
    chat_id: int = 0


class Repository:
    """Все операции с данными пользователей в одном месте."""

    def __init__(self, session_factory: sessionmaker) -> None:
        self._sessions = session_factory

    @classmethod
    def from_url(cls, database_url: str) -> Repository:
        """Создать репозиторий и таблицы по URL базы."""
        engine = create_database_engine(database_url)
        init_database(engine)
        return cls(create_session_factory(engine))

    def get_language(self, chat_id: int) -> str | None:
        """Вернуть язык пользователя или None, если его нет."""
        with self._sessions() as session:
            user = session.get(User, chat_id)
            return user.language if user else None

    def ensure_user(self, chat_id: int) -> str | None:
        """Создать пользователя при первом обращении и вернуть его язык."""
        with self._sessions() as session:
            user = session.get(User, chat_id)
            if user is None:
                user = User(chat_id=chat_id, language=None)
                session.add(user)
                session.commit()
            return user.language

    def set_language(self, chat_id: int, language: str) -> None:
        """Сохранить выбранный язык."""
        with self._sessions() as session:
            user = session.get(User, chat_id)
            if user is None:
                user = User(chat_id=chat_id)
                session.add(user)
            user.language = language
            session.commit()

    def add_subscription(
        self,
        chat_id: int,
        *,
        name: str,
        lat: float,
        lon: float,
        radius_km: int,
        place_id: str | None = None,
    ) -> SubscriptionView:
        """Добавить подписку на место с заданным радиусом."""
        with self._sessions() as session:
            user = session.get(User, chat_id)
            if user is None:
                user = User(chat_id=chat_id)
                session.add(user)
            subscription = Subscription(
                chat_id=chat_id,
                place_id=place_id,
                name=name,
                lat=lat,
                lon=lon,
                radius_km=radius_km,
            )
            session.add(subscription)
            session.commit()
            return SubscriptionView(
                id=subscription.id,
                name=subscription.name,
                lat=subscription.lat,
                lon=subscription.lon,
                radius_km=subscription.radius_km,
                chat_id=chat_id,
            )

    def list_subscriptions(self, chat_id: int) -> list[SubscriptionView]:
        """Все подписки пользователя."""
        with self._sessions() as session:
            rows = session.scalars(
                select(Subscription)
                .where(Subscription.chat_id == chat_id)
                .order_by(Subscription.id)
            ).all()
            return [
                SubscriptionView(
                    id=row.id,
                    name=row.name,
                    lat=row.lat,
                    lon=row.lon,
                    radius_km=row.radius_km,
                    chat_id=row.chat_id,
                )
                for row in rows
            ]

    def all_subscriptions(self) -> list[SubscriptionView]:
        """Все активные подписки (для пространственного индекса)."""
        with self._sessions() as session:
            rows = session.scalars(select(Subscription).order_by(Subscription.id)).all()
            return [
                SubscriptionView(
                    id=row.id,
                    name=row.name,
                    lat=row.lat,
                    lon=row.lon,
                    radius_km=row.radius_km,
                    chat_id=row.chat_id,
                )
                for row in rows
            ]

    def alert_exists(self, chat_id: int, cluster_id: str, within_hours: float) -> bool:
        """Было ли уже оповещение по этому пожару за последние within_hours часов."""
        cutoff = datetime.now(UTC) - timedelta(hours=within_hours)
        with self._sessions() as session:
            row = session.scalars(
                select(Alert)
                .where(
                    Alert.chat_id == chat_id,
                    Alert.cluster_id == cluster_id,
                    Alert.sent_at >= cutoff,
                )
                .limit(1)
            ).first()
            return row is not None

    def record_alert(
        self, chat_id: int, cluster_id: str, place_name: str | None = None
    ) -> None:
        """Записать факт отправки, чтобы не дублировать оповещение."""
        with self._sessions() as session:
            session.add(
                Alert(chat_id=chat_id, cluster_id=cluster_id, place_name=place_name)
            )
            session.commit()

    def delete_subscription(self, chat_id: int, subscription_id: int) -> bool:
        """Удалить одну подписку; True, если она была найдена."""
        with self._sessions() as session:
            subscription = session.get(Subscription, subscription_id)
            if subscription is None or subscription.chat_id != chat_id:
                return False
            session.delete(subscription)
            session.commit()
            return True

    def delete_user(self, chat_id: int) -> None:
        """Полностью удалить пользователя и все его подписки."""
        with self._sessions() as session:
            user = session.get(User, chat_id)
            if user is not None:
                session.delete(user)
                session.commit()
