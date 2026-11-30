#!/bin/sh
# СтепьСигнал © 2026 Айтхожин Амир, Матвеев Артём.
# Готовит data/ на Fly.io (том монтируется поверх каталога из образа).

set -e

mkdir -p /app/data/archive /app/data/results /app/data/settlements /app/logs

if [ ! -f /app/data/industrial.yaml ] && [ -f /app/defaults/industrial.yaml ]; then
  cp /app/defaults/industrial.yaml /app/data/industrial.yaml
fi
if [ ! -f /app/data/pilot.yaml ] && [ -f /app/defaults/pilot.yaml ]; then
  cp /app/defaults/pilot.yaml /app/data/pilot.yaml
fi

exec "$@"
