# Запуск проекта у себя дома (для друга/товарища)

Проект запускается локально на любом ПК с Python 3.11+. Но есть два правила:

1. **Нельзя использовать чужой `BOT_TOKEN` одновременно.** Telegram разрешает только
   один процесс опроса на токен. Если запустить тот же токен у двух людей, один из ботов
   будет падать с конфликтом `getUpdates`. Создай своего бота через [@BotFather](https://t.me/BotFather).
2. `data/settlements.sqlite` **не лежит в Git** (он строится скриптом). Либо построй его
   сам, либо попроси у авторов готовый файл.

## Windows (PowerShell)

```powershell
git clone https://github.com/aramroki/--- StepSignal
cd StepSignal
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
notepad .env
```

В `.env` вставь **свой** `BOT_TOKEN`. `FIRMS_MAP_KEY` можно оставить заглушкой —
команды бота будут работать, а оповещения о пожарах просто не придут.

Построй базу пунктов (займёт несколько минут, нужен интернет):

```powershell
python scripts/build_settlements.py
```

Запуск:

```powershell
python -m stepsignal.bot
```

Проверка в Telegram: `/start`, `/help`, `/about`, `/search`, `/my`.

## Linux / macOS

```bash
git clone https://github.com/aramroki/--- StepSignal
cd StepSignal
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
nano .env
python scripts/build_settlements.py
python -m stepsignal.bot
```

## Тесты

```bash
python -m pytest -q
ruff check .
```

## Что не будет работать «из коробки»

- `data/pilot.yaml` и `data/archive/` пусты — реальных оповещений и backtest не будет.
- `FIRMS_MAP_KEY` нужен только для оповещений; без него бот отвечает на команды,
  но опрос FIRMS пропускается с предупреждением в логе.

## Авторы

Айтхожин Амир (Aitkhozhin Amir), Матвеев Артём (Matveev Artem), 2026, Казахстан.
