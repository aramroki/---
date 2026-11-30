# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты каркаса: авторство, лицензия, секреты, отсутствие выдуманных данных."""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTHORS_EN = ("Aitkhozhin Amir", "Matveev Artem")
AUTHORS_RU = ("Айтхожин Амир", "Матвеев Артём")


def _read(relative_path: str) -> str:
    """Прочитать текстовый файл проекта в UTF-8."""
    return (ROOT / relative_path).read_text(encoding="utf-8")


def test_license_mentions_both_authors_and_year() -> None:
    """LICENSE: MIT и оба автора, 2026 год."""
    text = _read("LICENSE")
    assert "MIT License" in text
    assert "Copyright (c) 2026 Aitkhozhin Amir, Matveev Artem" in text


def test_pyproject_authors() -> None:
    """pyproject.toml: ровно два автора, без лишних."""
    data = tomllib.loads(_read("pyproject.toml"))
    names = tuple(author["name"] for author in data["project"]["authors"])
    assert names == AUTHORS_EN


def test_citation_authors_and_year() -> None:
    """CITATION.cff: оба автора и год 2026."""
    text = _read("CITATION.cff")
    assert "year: 2026" in text
    for author in AUTHORS_EN:
        assert author.split()[-1] in text


def test_readme_authors_and_disclaimer() -> None:
    """README: раздел «Авторы» и обязательная пометка про 112."""
    text = _read("README.md")
    assert "## Авторы" in text
    for author in AUTHORS_RU:
        assert author in text
    assert "Это не замена 112. При опасности звоните 112." in text


def test_every_python_file_has_authorship_header() -> None:
    """Каждый .py файл начинается коротким комментарием с авторами."""
    python_files = sorted(ROOT.rglob("*.py"))
    assert python_files, "В репозитории нет .py файлов"
    for path in python_files:
        if ".venv" in path.parts:
            continue
        first_line = path.read_text(encoding="utf-8").splitlines()[0]
        assert "© 2026 Айтхожин Амир, Матвеев Артём" in first_line, path


def test_secrets_are_not_committed() -> None:
    """.env в .gitignore, а в .env.example только заглушки."""
    assert ".env\n" in _read(".gitignore")
    example = _read(".env.example")
    assert "BOT_TOKEN=123456789:PLACEHOLDER_REPLACE_ME" in example
    assert "FIRMS_MAP_KEY=PLACEHOLDER_REPLACE_ME" in example


def test_no_invented_pilot_data() -> None:
    """Пилотные места и промышленные точки пока пусты — данные не выдумываются."""
    assert "pilot_settlements: []" in _read("data/pilot.yaml")
    assert "industrial_sources: []" in _read("data/industrial.yaml")
