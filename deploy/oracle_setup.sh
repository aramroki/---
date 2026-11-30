#!/usr/bin/env bash
# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
# Первый запуск бота на облачном VM (Ubuntu). Секреты не печатаются.

set -euo pipefail

REPO_URL="https://github.com/aramroki/---"
APP_DIR="${HOME}/StepSignal"

echo "==> 1. Установка Docker и git"
sudo apt update -y
sudo apt install -y docker.io docker-compose-plugin git
sudo usermod -aG docker "$USER" || true

echo "==> 2. Клонирование/обновление репозитория"
if [ -d "${APP_DIR}/.git" ]; then
  cd "${APP_DIR}"
  git pull --ff-only
else
  git clone "${REPO_URL}" "${APP_DIR}"
  cd "${APP_DIR}"
fi

echo "==> 3. Проверка .env"
if [ ! -f .env ]; then
  cp .env.example .env
  echo "Создан .env. Откройте его и вставьте BOT_TOKEN и FIRMS_MAP_KEY:"
  echo "  nano ${APP_DIR}/.env"
  echo "Затем запустите скрипт ещё раз."
  exit 0
fi

if grep -q "PLACEHOLDER_REPLACE_ME" .env; then
  echo "В .env ещё есть заглушки PLACEHOLDER_REPLACE_ME."
  echo "Заполните BOT_TOKEN и FIRMS_MAP_KEY: nano ${APP_DIR}/.env"
  exit 1
fi

echo "==> 4. Сборка образа"
sudo docker compose build

echo "==> 5. База населённых пунктов"
if [ ! -f data/settlements.sqlite ]; then
  echo "База не найдена — строим из OSM и GeoNames (это может занять несколько минут)..."
  sudo docker compose run --rm bot python scripts/build_settlements.py
else
  echo "База уже есть, пропускаем построение."
fi

echo "==> 6. Запуск бота"
sudo docker compose up -d
sudo docker compose ps

echo "==> Готово. Логи:"
echo "  sudo docker compose logs -f bot"
echo "Проверка здоровья:"
echo "  sudo docker compose exec bot python scripts/healthcheck.py"
