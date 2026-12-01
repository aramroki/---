# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Клавиатуры бота: язык, выбор места, радиус, управление подписками."""

from __future__ import annotations

from collections.abc import Sequence

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from stepsignal.config import Settings
from stepsignal.i18n.translator import Translator
from stepsignal.settlements.search import PlaceMatch
from stepsignal.storage.repository import SubscriptionView


def language_keyboard(t: Translator) -> InlineKeyboardMarkup:
    """Выбор языка."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=t("btn_ru"), callback_data="lang:ru"),
                InlineKeyboardButton(text=t("btn_kk"), callback_data="lang:kk"),
            ]
        ]
    )


def places_keyboard(
    places: Sequence[PlaceMatch], t: Translator, *, include_exact: bool = False
) -> InlineKeyboardMarkup:
    """Кнопки с найденными местами и (по желанию) точкой на карте."""
    rows = [
        [InlineKeyboardButton(text=place.label(), callback_data=f"place:{index}")]
        for index, place in enumerate(places)
    ]
    if include_exact:
        rows.append(
            [InlineKeyboardButton(text=t("btn_exact"), callback_data="exact:0")]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def radius_keyboard(settings: Settings, t: Translator) -> InlineKeyboardMarkup:
    """Быстрый выбор радиуса и ввод своего значения."""
    radii = sorted({10, settings.default_radius_km, 50})
    row = [
        InlineKeyboardButton(text=f"{radius} км", callback_data=f"radius:{radius}")
        for radius in radii
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            row,
            [
                InlineKeyboardButton(
                    text=t("btn_radius_custom"), callback_data="radius:custom"
                )
            ],
        ]
    )


def subscriptions_keyboard(
    subscriptions: Sequence[SubscriptionView], t: Translator
) -> InlineKeyboardMarkup:
    """Кнопки удаления подписок."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"{t('btn_delete')}: {item.name}",
                    callback_data=f"subdel:{item.id}",
                )
            ]
            for item in subscriptions
        ]
    )


def location_keyboard(t: Translator) -> ReplyKeyboardMarkup:
    """Кнопка отправки геолокации."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t("btn_location"), request_location=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def menu_keyboard() -> ReplyKeyboardMarkup:
    """Постоянное меню команд внизу экрана Telegram."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="/search"), KeyboardButton(text="/map")],
            [KeyboardButton(text="/my"), KeyboardButton(text="/coords")],
            [KeyboardButton(text="/lang"), KeyboardButton(text="/help")],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def map_navigation_keyboard(t: Translator, index: int, total: int) -> InlineKeyboardMarkup:
    """Кнопки «предыдущая/следующая карта»."""
    buttons: list[InlineKeyboardButton] = []
    if index > 0:
        buttons.append(
            InlineKeyboardButton(text=t("map_prev"), callback_data=f"map:{index - 1}")
        )
    if index < total - 1:
        buttons.append(
            InlineKeyboardButton(text=t("map_next"), callback_data=f"map:{index + 1}")
        )
    return InlineKeyboardMarkup(inline_keyboard=[buttons] if buttons else [])
