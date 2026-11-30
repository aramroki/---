# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
"""Точка входа Telegram-бота (запуск: python -m stepsignal.bot)."""

from __future__ import annotations

import asyncio
import logging
from functools import partial
from logging.handlers import RotatingFileHandler

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from stepsignal.bot.handlers import router
from stepsignal.bot.middleware import DependenciesMiddleware
from stepsignal.bot.queue import BroadcastQueue
from stepsignal.config import PROJECT_ROOT, Settings
from stepsignal.i18n import Translator
from stepsignal.monitoring import Monitor
from stepsignal.risk.poller import poll_once
from stepsignal.storage import Repository

LOG = logging.getLogger(__name__)


async def run_bot(settings: Settings) -> None:
    """Собрать приложение и запустить polling."""
    repo = Repository.from_url(settings.database_url)
    translators = Translator.load_all()
    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.update.middleware(DependenciesMiddleware(repo, translators, settings))
    dispatcher.include_router(router)

    monitor = Monitor()
    queue = BroadcastQueue(
        bot, repo, max_per_second=settings.telegram_max_per_second, monitor=monitor
    )
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        partial(
            poll_once,
            settings=settings,
            repo=repo,
            translators=translators,
            queue=queue,
            monitor=monitor,
        ),
        trigger="interval",
        minutes=settings.poll_minutes,
        id="firms-poll",
        replace_existing=True,
    )
    scheduler.add_job(
        lambda: LOG.info("Мониторинг: %s", monitor.snapshot()),
        trigger="interval",
        minutes=60,
        id="monitor-log",
        replace_existing=True,
    )
    await queue.start()
    scheduler.start()
    LOG.info(
        "Бот запущен. База пунктов: %s, опрос каждые %s мин",
        settings.settlements_db.name,
        settings.poll_minutes,
    )
    try:
        await dispatcher.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await queue.stop()
        await bot.session.close()


def main() -> int:
    """Инициализация логов, настроек и запуск бота."""
    try:
        settings = Settings.from_env()
    except ValueError as exc:
        print(f"Ошибка конфигурации: {exc}")
        print("Скопируйте .env.example в .env и заполните BOT_TOKEN.")
        return 1

    log_format = "%(asctime)s %(levelname)s %(name)s: %(message)s"
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format=log_format,
    )
    if settings.log_file:
        log_path = PROJECT_ROOT / settings.log_file
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            log_path, maxBytes=10_000_000, backupCount=3, encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter(log_format))
        logging.getLogger().addHandler(handler)
    # httpx на INFO печатает полный URL, а в URL FIRMS есть ключ.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    asyncio.run(run_bot(settings))
    return 0
