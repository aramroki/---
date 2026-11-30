# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты разбора пользовательского ввода и клавиатур."""

from pathlib import Path

from stepsignal.bot.helpers import parse_coordinates, parse_radius
from stepsignal.bot.keyboards import language_keyboard, places_keyboard, radius_keyboard
from stepsignal.config import Settings
from stepsignal.i18n import Translator
from stepsignal.settlements.search import PlaceMatch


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
