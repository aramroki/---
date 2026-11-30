# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Загрузка переводов и простой доступ к текстам по ключу."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import yaml

DEFAULT_LANGUAGE = "ru"
SUPPORTED_LANGUAGES = ("ru", "kk")
I18N_DIR = Path(__file__).resolve().parent


class Translator:
    """Хранит тексты одного языка и умеет подставлять параметры."""

    def __init__(self, texts: Mapping[str, str], language: str = DEFAULT_LANGUAGE) -> None:
        self.language = language if language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
        self._texts = dict(texts)

    @classmethod
    def load_all(cls, directory: Path = I18N_DIR) -> dict[str, Translator]:
        """Загрузить все YAML-файлы из каталога переводов."""
        result: dict[str, Translator] = {}
        for language in SUPPORTED_LANGUAGES:
            path = directory / f"{language}.yaml"
            if not path.exists():
                continue
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            result[language] = cls(
                {str(key): str(value) for key, value in data.items()}, language
            )
        if DEFAULT_LANGUAGE not in result:
            raise RuntimeError("Не найден файл переводов ru.yaml")
        return result

    def t(self, key: str, **params: object) -> str:
        """Вернуть текст с подставленными параметрами."""
        template = self._texts.get(key)
        if template is None:
            return key
        return template.format(**params)

    def __call__(self, key: str, **params: object) -> str:
        """Короткая запись: t('ключ') вместо t.t('ключ')."""
        return self.t(key, **params)
