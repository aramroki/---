# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Хендлеры бота: запуск, языки, поиск места, геолокация, координаты, подписки."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InputMediaPhoto,
    Message,
    ReplyKeyboardRemove,
)

from stepsignal.bot.helpers import (
    answer,
    can_add_subscription,
    parse_coordinates,
    parse_radius,
    translator_for,
)
from stepsignal.bot.keyboards import (
    language_keyboard,
    location_keyboard,
    map_navigation_keyboard,
    menu_keyboard,
    places_keyboard,
    radius_keyboard,
    subscriptions_keyboard,
)
from stepsignal.bot.states import BotStates
from stepsignal.config import Settings
from stepsignal.i18n.translator import Translator
from stepsignal.maps import render_subscription_map
from stepsignal.settlements.search import PlaceMatch, nearest_places, search_by_name
from stepsignal.stats import format_stats, load_summaries
from stepsignal.storage.repository import Repository, SubscriptionView

router = Router()
Dependencies = dict[str, Any]


def _note(text: str, t: Translator) -> str:
    """Добавить обязательную пометку про 112 к каждому сообщению."""
    return f"{text}\n\n{t('disclaimer')}"


def _place_to_dict(place: PlaceMatch) -> dict[str, Any]:
    """Подготовить место для хранения в FSM."""
    return {
        "id": place.id,
        "name": place.name,
        "lat": place.lat,
        "lon": place.lon,
        "region": place.region,
        "district": place.district,
    }


def _place_from_dict(data: Mapping[str, Any]) -> PlaceMatch:
    """Восстановить место из FSM."""
    return PlaceMatch(
        id=int(data["id"]),
        name=str(data["name"]),
        name_ru=None,
        name_kk=None,
        lat=float(data["lat"]),
        lon=float(data["lon"]),
        region=data.get("region"),
        district=data.get("district"),
        place="",
    )


def _translator(
    chat_id: int, repo: Repository, translators: Mapping[str, Translator]
) -> Translator:
    """Переводчик для пользователя."""
    return translator_for(repo, chat_id, translators)


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Приветствие и выбор языка при первом запуске."""
    await state.clear()
    language = repo.ensure_user(message.chat.id)
    if language is None:
        t = translators["ru"]
        await answer(
            message,
            _note(t("language_question"), t),
            reply_markup=language_keyboard(t),
        )
        return
    t = translators.get(language, translators["ru"])
    text = f"{t('start')}\n\n{t('menu_hint')}"
    await answer(message, _note(text, t), reply_markup=menu_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def callback_language(
    callback: CallbackQuery,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Сохранить выбранный язык."""
    language = (callback.data or "").split(":", 1)[-1]
    if language not in translators:
        language = "ru"
    repo.set_language(callback.from_user.id, language)
    await callback.answer()
    if callback.message is None:
        return
    t = translators[language]
    text = f"{t('language_saved')}\n\n{t('start')}\n\n{t('menu_hint')}"
    await answer(callback.message, _note(text, t), reply_markup=menu_keyboard())


@router.message(Command("lang"))
async def cmd_language(
    message: Message,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Показать выбор языка."""
    t = _translator(message.chat.id, repo, translators)
    await answer(message, _note(t("language_question"), t), reply_markup=language_keyboard(t))


@router.message(Command("help"))
async def cmd_help(
    message: Message,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Список команд."""
    t = _translator(message.chat.id, repo, translators)
    await answer(message, _note(t("help"), t))


@router.message(Command("about"))
async def cmd_about(
    message: Message,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """О проекте, авторах и лицензии."""
    t = _translator(message.chat.id, repo, translators)
    await answer(message, _note(t("about"), t))


@router.message(Command("stats"))
async def cmd_stats(
    message: Message,
    repo: Repository,
    translators: dict[str, Translator],
    settings: Settings,
) -> None:
    """Табель точности из результатов backtest."""
    t = _translator(message.chat.id, repo, translators)
    summaries = load_summaries(settings.stats_summary_path)
    await answer(message, _note(format_stats(summaries, t), t))


@router.message(Command("map"))
async def cmd_map(
    message: Message,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Показать карту первой подписки."""
    subscriptions = repo.list_subscriptions(message.chat.id)
    t = _translator(message.chat.id, repo, translators)
    if not subscriptions:
        await answer(message, _note(t("map_empty"), t))
        return
    await _send_map(message, 0, subscriptions, t)


def _map_content(
    item: SubscriptionView, index: int, total: int, t: Translator
) -> tuple[bytes, str]:
    """Подготовить PNG карты и подпись к ней."""
    png = render_subscription_map(item.lat, item.lon, item.radius_km)
    caption = t(
        "map_title",
        index=index + 1,
        total=total,
        name=item.name,
        radius=item.radius_km,
    )
    return png, _note(caption, t)


async def _send_map(
    target: Message,
    index: int,
    subscriptions: list[SubscriptionView],
    t: Translator,
) -> None:
    """Отправить карту с кнопками переключения."""
    item = subscriptions[index]
    png, caption = _map_content(item, index, len(subscriptions), t)
    await target.answer_photo(
        BufferedInputFile(png, filename="map.png"),
        caption=caption,
        reply_markup=map_navigation_keyboard(t, index, len(subscriptions)),
    )


@router.callback_query(F.data.startswith("map:"))
async def callback_map(
    callback: CallbackQuery,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Переключиться на следующую/предыдущую карту подписки."""
    await callback.answer()
    if callback.message is None:
        return
    subscriptions = repo.list_subscriptions(callback.from_user.id)
    if not subscriptions:
        return
    t = _translator(callback.from_user.id, repo, translators)
    index = int((callback.data or "map:0").split(":", 1)[-1])
    index = max(0, min(index, len(subscriptions) - 1))
    png, caption = _map_content(subscriptions[index], index, len(subscriptions), t)
    await callback.message.edit_media(
        InputMediaPhoto(
            media=BufferedInputFile(png, filename="map.png"), caption=caption
        ),
        reply_markup=map_navigation_keyboard(t, index, len(subscriptions)),
    )


@router.message(Command("search"))
async def cmd_search(
    message: Message,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Запросить название населённого пункта."""
    await state.set_state(BotStates.waiting_search)
    t = _translator(message.chat.id, repo, translators)
    await answer(message, _note(t("search_prompt"), t))


@router.message(BotStates.waiting_search, F.text)
async def process_search(
    message: Message,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
    settings: Settings,
) -> None:
    """Найти пункты по названию, показать варианты с областью и районом."""
    t = _translator(message.chat.id, repo, translators)
    places = search_by_name(settings.settlements_db, message.text or "")
    if not places:
        await answer(message, _note(t("search_no_results"), t))
        return
    await state.update_data(candidates=[_place_to_dict(place) for place in places])
    text = t("search_choose", count=len(places))
    if len(places) == 10:
        text += "\n" + t("more_results", count=len(places))
    await answer(
        message,
        _note(text, t),
        reply_markup=places_keyboard(places, t),
    )


@router.message(Command("location"))
async def cmd_location(
    message: Message,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Предложить отправить геолокацию."""
    await state.set_state(BotStates.waiting_coords)
    t = _translator(message.chat.id, repo, translators)
    await answer(message, _note(t("location_prompt"), t), reply_markup=location_keyboard(t))


@router.message(Command("coords"))
async def cmd_coords(
    message: Message,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Запросить координаты вручную."""
    await state.set_state(BotStates.waiting_coords)
    t = _translator(message.chat.id, repo, translators)
    await answer(message, _note(t("coords_prompt"), t), reply_markup=ReplyKeyboardRemove())


@router.message(BotStates.waiting_coords, F.location)
async def process_location(
    message: Message,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
    settings: Settings,
) -> None:
    """Найти ближайшие пункты к присланной геолокации."""
    if message.location is None:
        return
    lat, lon = message.location.latitude, message.location.longitude
    places = nearest_places(settings.settlements_db, lat, lon)
    await state.update_data(
        candidates=[_place_to_dict(place) for place in places],
        exact_lat=lat,
        exact_lon=lon,
    )
    t = _translator(message.chat.id, repo, translators)
    await answer(
        message,
        _note(t("place_choose"), t),
        reply_markup=places_keyboard(places, t, include_exact=True),
    )


@router.message(BotStates.waiting_coords, F.text)
async def process_coords(
    message: Message,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
    settings: Settings,
) -> None:
    """Разобрать введённые координаты и показать ближайшие места."""
    t = _translator(message.chat.id, repo, translators)
    parsed = parse_coordinates(message.text or "")
    if parsed is None:
        await answer(message, _note(t("coords_invalid"), t))
        return
    lat, lon = parsed
    places = nearest_places(settings.settlements_db, lat, lon)
    await state.update_data(
        candidates=[_place_to_dict(place) for place in places],
        exact_lat=lat,
        exact_lon=lon,
    )
    await answer(
        message,
        _note(t("place_choose"), t),
        reply_markup=places_keyboard(places, t, include_exact=True),
    )


@router.callback_query(F.data.startswith("place:"))
async def callback_place(
    callback: CallbackQuery,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
    settings: Settings,
) -> None:
    """Выбрать место из списка и перейти к радиусу."""
    await callback.answer()
    if callback.message is None:
        return
    index = int((callback.data or "place:0").split(":", 1)[-1])
    data = await state.get_data()
    candidates = data.get("candidates", [])
    if index >= len(candidates):
        return
    selected = _place_from_dict(candidates[index])
    await state.update_data(selected=_place_to_dict(selected))
    await state.set_state(BotStates.waiting_radius)
    t = _translator(callback.from_user.id, repo, translators)
    text = t("radius_prompt", name=selected.name, default=settings.default_radius_km)
    await answer(
        callback.message,
        _note(text, t),
        reply_markup=radius_keyboard(settings, t),
    )


@router.callback_query(F.data == "exact:0")
async def callback_exact(
    callback: CallbackQuery,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
    settings: Settings,
) -> None:
    """Использовать саму присланную точку как место подписки."""
    await callback.answer()
    if callback.message is None:
        return
    data = await state.get_data()
    if "exact_lat" not in data or "exact_lon" not in data:
        return
    t = _translator(callback.from_user.id, repo, translators)
    selected = PlaceMatch(
        id=0,
        name=t("btn_exact"),
        name_ru=None,
        name_kk=None,
        lat=float(data["exact_lat"]),
        lon=float(data["exact_lon"]),
        region=None,
        district=None,
        place="",
    )
    await state.update_data(selected=_place_to_dict(selected))
    await state.set_state(BotStates.waiting_radius)
    text = t("radius_prompt", name=selected.name, default=settings.default_radius_km)
    await answer(
        callback.message,
        _note(text, t),
        reply_markup=radius_keyboard(settings, t),
    )


@router.callback_query(F.data.startswith("radius:"))
async def callback_radius(
    callback: CallbackQuery,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
    settings: Settings,
) -> None:
    """Сохранить выбранный радиус или запросить своё значение."""
    await callback.answer()
    if callback.message is None:
        return
    value = (callback.data or "").split(":", 1)[-1]
    t = _translator(callback.from_user.id, repo, translators)
    if value == "custom":
        await state.set_state(BotStates.waiting_custom_radius)
        text = t(
            "radius_custom_prompt",
            minimum=settings.min_radius_km,
            maximum=settings.max_radius_km,
        )
        await answer(callback.message, _note(text, t))
        return
    radius = parse_radius(value, settings)
    if radius is None:
        await answer(
            callback.message,
            _note(
                t("radius_invalid", minimum=settings.min_radius_km, maximum=settings.max_radius_km),
                t,
            ),
        )
        return
    await _save_subscription(
        callback.message, callback.from_user.id, state, repo, translators, radius, settings
    )


@router.message(BotStates.waiting_custom_radius, F.text)
async def process_custom_radius(
    message: Message,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
    settings: Settings,
) -> None:
    """Проверить введённый вручную радиус."""
    radius = parse_radius(message.text or "", settings)
    t = _translator(message.chat.id, repo, translators)
    if radius is None:
        await answer(
            message,
            _note(
                t("radius_invalid", minimum=settings.min_radius_km, maximum=settings.max_radius_km),
                t,
            ),
        )
        return
    await _save_subscription(
        message, message.chat.id, state, repo, translators, radius, settings
    )


async def _save_subscription(
    target: Message,
    chat_id: int,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
    radius: int,
    settings: Settings,
) -> None:
    """Записать подписку в базу и подтвердить пользователю."""
    data = await state.get_data()
    selected = data.get("selected")
    if not selected:
        return
    t = _translator(chat_id, repo, translators)
    if not can_add_subscription(repo, chat_id, settings):
        await state.clear()
        await answer(
            target,
            _note(t("limit_reached", max=settings.max_subscriptions), t),
            reply_markup=menu_keyboard(),
        )
        return
    place = _place_from_dict(selected)
    repo.add_subscription(
        chat_id,
        name=place.name,
        lat=place.lat,
        lon=place.lon,
        radius_km=radius,
        place_id=str(place.id) if place.id else None,
    )
    await state.clear()
    await answer(
        target,
        _note(t("subscribed", name=place.name, radius=radius), t),
        reply_markup=menu_keyboard(),
    )


@router.message(Command("my"))
async def cmd_my(
    message: Message,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Показать все подписки с кнопками удаления."""
    await _send_my(message, message.chat.id, repo, translators)


async def _send_my(
    target: Message,
    chat_id: int,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Отправить список подписок."""
    t = _translator(chat_id, repo, translators)
    subscriptions = repo.list_subscriptions(chat_id)
    if not subscriptions:
        await answer(target, _note(t("my_empty"), t))
        return
    lines = [t("my_title", count=len(subscriptions))]
    lines.extend(
        t("my_item", index=index + 1, name=item.name, radius=item.radius_km)
        for index, item in enumerate(subscriptions)
    )
    await answer(
        target,
        _note("\n".join(lines), t),
        reply_markup=subscriptions_keyboard(subscriptions, t),
    )


@router.callback_query(F.data.startswith("subdel:"))
async def callback_delete_subscription(
    callback: CallbackQuery,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Удалить одну подписку."""
    subscription_id = int((callback.data or "subdel:0").split(":", 1)[-1])
    repo.delete_subscription(callback.from_user.id, subscription_id)
    await callback.answer()
    if callback.message is not None:
        await _send_my(callback.message, callback.from_user.id, repo, translators)


@router.message(Command("stop", "delete_me"))
async def cmd_stop(
    message: Message,
    state: FSMContext,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Полностью удалить данные пользователя."""
    t = _translator(message.chat.id, repo, translators)
    repo.delete_user(message.chat.id)
    await state.clear()
    await answer(message, _note(t("stopped"), t), reply_markup=ReplyKeyboardRemove())


@router.message()
async def unknown_message(
    message: Message,
    repo: Repository,
    translators: dict[str, Translator],
) -> None:
    """Ответ на неизвестное сообщение."""
    t = _translator(message.chat.id, repo, translators)
    await answer(message, _note(t("unknown"), t))
