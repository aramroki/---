# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Тесты разбора OSM/GeoNames, сопоставления и статистики (без сети)."""

from __future__ import annotations

from pathlib import Path

from stepsignal.settlements.build import (
    GeoNamesPlace,
    Settlement,
    add_geonames_only,
    collect_stats,
    deduplicate,
    enrich_from_geonames,
    haversine_km,
    parse_admin_codes,
    parse_alternate_names,
    parse_geonames_row,
    parse_osm_elements,
    write_database,
)

ADMIN1 = parse_admin_codes("KZ.01\tAbai\tAbai\t1\nKZ.02\tAlmaty Region\tAlmaty\t2\n")
ADMIN2 = parse_admin_codes(
    "KZ.01.01\tAbai District\tAbai\t10\nKZ.02.01\tAlmaty District\tAlmaty\t20\n"
)


def _geo(
    geonameid: str,
    name: str,
    lat: float,
    lon: float,
    *,
    names: tuple[str, ...] | None = None,
) -> GeoNamesPlace:
    """Создать тестовую запись GeoNames."""
    return GeoNamesPlace(
        geonameid=geonameid,
        name=name,
        lat=lat,
        lon=lon,
        place="village",
        region="Abai",
        district="Abai District",
        population=100,
        name_ru=name,
        name_kk=None,
        names=names or (name,),
    )


def test_osm_node_and_way_center() -> None:
    """Разбираем node с lat/lon и way с center; безымянные пропускаем."""
    payload = {
        "elements": [
            {
                "type": "node",
                "id": 1,
                "lat": 50.0,
                "lon": 80.0,
                "tags": {"place": "village", "name": "Тестовка", "population": "1 234"},
            },
            {
                "type": "way",
                "id": 2,
                "center": {"lat": 51.0, "lon": 81.0},
                "tags": {
                    "place": "town",
                    "name": "Городок",
                    "name:ru": "Городок",
                    "name:kk": "Қалашық",
                },
            },
            {"type": "node", "id": 3, "lat": 52.0, "lon": 82.0, "tags": {"place": "village"}},
        ]
    }
    result = parse_osm_elements(payload)
    assert len(result) == 2
    assert result[0].source_id == "node/1"
    assert result[0].population == 1234
    assert (result[0].lat, result[0].lon) == (50.0, 80.0)
    assert result[1].source_id == "way/2"
    assert result[1].name_kk == "Қалашық"
    assert result[1].name_ru == "Городок"


def test_parse_alternate_names_prefers_explicit_language_tags() -> None:
    """Явные ru:/kk: имеют приоритет; одиночный кириллический вариант → ru."""
    ru, kk, names = parse_alternate_names("Almaty,Алматы,ru:Алматы,kk:Алматы")
    assert ru == "Алматы"
    assert kk == "Алматы"
    assert "Almaty" in names

    ru2, kk2, _ = parse_alternate_names("Saryan,Tasaral,Қарағанды")
    assert ru2 == "Қарағанды"  # документированная эвристика
    assert kk2 is None  # без явного kk: казахское название не угадываем


def test_parse_geonames_row_filters_and_admin_names() -> None:
    """Берём только населённые пункты KZ и подставляем область/район."""
    row = (
        "123\tАбай\tAbay\tAbay,ru:Абай,kk:Абай\t49.0\t80.0\tP\tPPLA2\tKZ\t\t01\t01\t"
        "\t\t5000\t\t\tAsia/Almaty\t2024-01-01"
    )
    place = parse_geonames_row(row, ADMIN1, ADMIN2)
    assert place is not None
    assert place.region == "Abai"
    assert place.district == "Abai District"
    assert place.population == 5000
    assert place.place == "town"
    assert place.name_kk == "Абай"

    abandoned = row.replace("\tP\tPPLA2\t", "\tP\tPPLQ\t")
    assert parse_geonames_row(abandoned, ADMIN1, ADMIN2) is None


def test_enrichment_fills_only_missing_fields() -> None:
    """GeoNames заполняет пустые поля, но не перетирает данные OSM."""
    settlement = Settlement(
        source="osm",
        source_id="node/1",
        name="Абай",
        lat=49.001,
        lon=80.001,
        place="village",
        name_ru="Абай",
    )
    geo = [_geo("123", "Абай", 49.0, 80.0, names=("Абай", "Abay"))]
    used = enrich_from_geonames([settlement], geo)
    assert used == {"123"}
    assert settlement.region == "Abai"
    assert settlement.district == "Abai District"
    assert settlement.name_ru == "Абай"
    assert settlement.name_kk is None

    far = Settlement("osm", "node/2", "Другое", 45.0, 70.0, "village")
    enrich_from_geonames([far], geo)
    assert far.region is None


def test_geonames_only_does_not_duplicate_nearby_osm() -> None:
    """GeoNames-пункт рядом с уже существующим не добавляется повторно."""
    osm = [Settlement("osm", "node/1", "Абай", 49.0, 80.0, "village")]
    extra = _geo("999", "Дальний", 49.5, 80.5)
    add_geonames_only(osm, [_geo("123", "Абай", 49.0, 80.0), extra], {"123"})
    assert len(osm) == 2
    assert osm[1].source == "geonames"
    assert osm[1].geonames_id == "999"


def test_geonames_only_skips_cross_language_duplicate() -> None:
    """Алматы из GeoNames не добавляется второй раз рядом с OSM «Алматы»."""
    osm = [
        Settlement(
            "osm", "node/1", "Алматы", 43.2364, 76.9457, "city", name_ru="Алматы"
        )
    ]
    geo = _geo("77", "Almaty", 43.2400, 76.9400, names=("Almaty", "Алматы"))
    add_geonames_only(osm, [geo], set())
    assert len(osm) == 1


def test_deduplicate_exact_same_place() -> None:
    """Одинаковые название и координаты дают одну запись."""
    items = [
        Settlement("osm", "node/1", "Ауыл", 50.0, 80.0, "village"),
        Settlement("osm", "node/2", "Ауыл", 50.0, 80.0, "village"),
        Settlement("osm", "node/3", "Другой", 50.0001, 80.0001, "village"),
    ]
    assert len(deduplicate(items)) == 2


def test_database_stats_missing_names(tmp_path: Path) -> None:
    """Статистика считает пропуски ru/kk и разбивку по областям."""
    settlements = [
        Settlement("osm", "node/1", "Один", 50.0, 80.0, "village", region="Abai"),
        Settlement(
            "osm",
            "node/2",
            "Два",
            51.0,
            81.0,
            "town",
            name_ru="Два",
            region="Almaty Region",
        ),
    ]
    database = tmp_path / "settlements.sqlite"
    write_database(settlements, database)
    stats = collect_stats(database)
    assert stats["total"] == 2
    assert stats["missing_name_ru"] == 1
    assert stats["missing_name_kk"] == 2
    assert dict(stats["by_region"]) == {"Abai": 1, "Almaty Region": 1}


def test_haversine_known_distance() -> None:
    """Гаверсинус: 1 градус широты ≈ 111.2 км."""
    distance = haversine_km(50.0, 80.0, 51.0, 80.0)
    assert 111.0 < distance < 111.5
