# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Модели SQLAlchemy: пользователь и его подписки на места."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Базовый класс для всех таблиц."""


class User(Base):
    """Пользователь бота: только chat_id, язык и подписки."""

    __tablename__ = "users"

    chat_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    language: Mapped[str | None] = mapped_column(String(8), nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))

    subscriptions: Mapped[list[Subscription]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    alerts: Mapped[list[Alert]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Subscription(Base):
    """Одно место пользователя со своим радиусом оповещения."""

    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chat_id: Mapped[int] = mapped_column(
        ForeignKey("users.chat_id", ondelete="CASCADE"), nullable=False
    )
    place_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    radius_km: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))

    user: Mapped[User] = relationship(back_populates="subscriptions")


class Alert(Base):
    """Факт отправки оповещения: нужно, чтобы не слать дубли по одному пожару."""

    __tablename__ = "alerts"
    __table_args__ = (Index("idx_alerts_chat_cluster", "chat_id", "cluster_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chat_id: Mapped[int] = mapped_column(
        ForeignKey("users.chat_id", ondelete="CASCADE"), nullable=False
    )
    cluster_id: Mapped[str] = mapped_column(String(128), nullable=False)
    place_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sent_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))

    user: Mapped[User] = relationship(back_populates="alerts")
