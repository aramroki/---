# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты переводов RU/KZ."""

from stepsignal.i18n import Translator
from stepsignal.i18n.translator import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES


def test_all_languages_have_same_keys() -> None:
    """В ru.yaml и kk.yaml должны быть одинаковые ключи."""
    translators = Translator.load_all()
    assert set(translators) == set(SUPPORTED_LANGUAGES)
    ru_keys = set(translators["ru"]._texts)
    kk_keys = set(translators["kk"]._texts)
    assert ru_keys == kk_keys


def test_disclaimer_present_in_both_languages() -> None:
    """Обязательная пометка есть на обоих языках."""
    translators = Translator.load_all()
    assert translators["ru"].t("disclaimer") == "Это не замена 112. При опасности звоните 112."
    assert "112" in translators["kk"].t("disclaimer")


def test_format_parameters_and_fallback() -> None:
    """Параметры подставляются, неизвестный ключ не падает."""
    translator = Translator.load_all()["ru"]
    assert "Алматы" in translator.t("subscribed", name="Алматы", radius=25)
    assert translator.t("нет_такого_ключа") == "нет_такого_ключа"
    assert Translator({}, "xx").language == DEFAULT_LANGUAGE
