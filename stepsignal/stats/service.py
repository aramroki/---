# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Подготовка текста команды /stats."""

from __future__ import annotations

from collections.abc import Sequence

from stepsignal.i18n.translator import Translator
from stepsignal.stats.models import BacktestSummary


def _value(value: int | float | None) -> str:
    """Пустые колонки показываем как прочерк, а не как ноль."""
    return "—" if value is None else str(value)


def format_stats(summaries: Sequence[BacktestSummary], t: Translator) -> str:
    """Подготовить табель точности для /stats."""
    if not summaries:
        return t("stats_no_data")
    lines = [t("stats_title")]
    for item in summaries:
        lines.append(
            t(
                "stats_line",
                scope=t("stats_pilot" if item.scope == "pilot" else "stats_country"),
                place=item.place,
                candidates=item.candidates,
                alerts=item.alerts,
                night=item.suppressed_night,
                wind=item.suppressed_wind,
                false_alarms=_value(item.false_alarms),
                misses=_value(item.misses),
                delay=_value(item.median_delay_h),
                error=_value(item.time_error_h),
            )
        )
    lines.append(t("stats_note"))
    return "\n".join(lines)
