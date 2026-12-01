# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты разбора пользовательского ввода и клавиатур."""

from pathlib import Path

from stepsignal.bot.commands import bot_commands
from stepsignal.bot.helpers import can_add_subscription, parse_coordinates, parse_radius
from stepsignal.bot.keyboards import (
    language_keyboard,
    map_navigation_keyboard,
    menu_keyboard,
    places_keyboard,
    radius_keyboard,
)
from stepsignal.config import Settings
from stepsignal.i18n import Translator
from stepsignal.settlements.search import PlaceMatch
from stepsignal.storage import Repository


def _settings() -> Settings:
    """Тестовые настройки без .env."""
    return Settings(
        bot_token="test-token",
        database_url="sqlite:///:memory:",
        settlements_db=Path("data/settlements.sqlite"),
    )


def test_parse_coordinates_formats() -> None:
    """Принимаем пробел, запятую и точку с запятой."""
    assert parse_coordinates("50.12 71.43") == (50.12, 71.43)
    assert parse_coordinates("50.12, 71.43") == (50.12, 71.43)
    assert parse_coordinates("50.12;71.43") == (50.12, 71.43)


def test_parse_coordinates_rejects_bad_input() -> None:
    """Не принимаем нечисла и значения вне диапазона."""
    assert parse_coordinates("алматы") is None
    assert parse_coordinates("50.12") is None
    assert parse_coordinates("100 200") is None


def test_parse_radius_limits() -> None:
    """Радиус — целое число от 10 до 50 км."""
    settings = _settings()
    assert parse_radius("25", settings) == 25
    assert parse_radius("10", settings) == 10
    assert parse_radius("50", settings) == 50
    assert parse_radius("9", settings) is None
    assert parse_radius("51", settings) is None
    assert parse_radius("25.5", settings) is None


def test_keyboards_contain_expected_buttons() -> None:
    """Язык, радиус и список мест дают нужные callback_data."""
    t = Translator.load_all()["ru"]
    assert [button.callback_data for button in language_keyboard(t).inline_keyboard[0]] == [
        "lang:ru",
        "lang:kk",
    ]
    markup = radius_keyboard(_settings(), t)
    radius_data = [
        button.callback_data for row in markup.inline_keyboard for button in row
    ]
    assert "radius:10" in radius_data
    assert "radius:25" in radius_data
    assert "radius:custom" in radius_data

    place = PlaceMatch(1, "Алматы", "Алматы", "Алматы", 43.2, 76.9, "Almaty", None, "city")
    markup = places_keyboard([place], t, include_exact=True)
    assert "Almaty" in markup.inline_keyboard[0][0].text
    assert markup.inline_keyboard[-1][0].callback_data == "exact:0"


def test_menu_has_map_button() -> None:
    """В постоянном меню есть /map и другие команды."""
    texts = [button.text for row in menu_keyboard().keyboard for button in row]
    assert "/map" in texts
    assert "/my" in texts


def test_map_navigation_buttons() -> None:
    """На средней карте есть обе кнопки переключения."""
    t = Translator.load_all()["ru"]
    markup = map_navigation_keyboard(t, 1, 3)
    assert [button.callback_data for button in markup.inline_keyboard[0]] == [
        "map:0",
        "map:2",
    ]
    assert map_navigation_keyboard(t, 0, 1).inline_keyboard == []


def test_bot_command_menu_on_both_languages() -> None:
    """Список для синей кнопки Menu содержит /map и описания на RU/KZ."""
    for language in ("ru", "kk"):
        commands = bot_commands(Translator.load_all()[language])
        names = [command.command for command in commands]
        assert "/start" not in names and "start" in names
        assert "map" in names
        assert all(command.description for command in commands)


def test_max_five_subscriptions(tmp_path: Path) -> None:
    """Шестую подписку добавить нельзя."""
    settings = _settings()
    assert settings.max_subscriptions == 5
    repo = Repository.from_url(f"sqlite:///{tmp_path.as_posix()}/bot.sqlite")
    repo.ensure_user(1)
    for index in range(5):
        repo.add_subscription(
            1, name=f"Место {index}", lat=50.0 + index, lon=80.0, radius_km=25
        )
    assert can_add_subscription(repo, 1, settings) is False
