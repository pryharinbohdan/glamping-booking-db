#!/usr/bin/env bash
set -euo pipefail

AUTO_CONFIRM="false"
if [ "${1:-}" = "-y" ] || [ "${1:-}" = "--yes" ]; then
  AUTO_CONFIRM="true"
  shift
fi

BACKUP_FILE="${1:-}"
if [ -z "$BACKUP_FILE" ] || [ ! -f "$BACKUP_FILE" ]; then
  echo "Використання: $0 [-y] <шлях_до_файлу.dump>" >&2
  exit 1
fi

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

DB_NAME="${POSTGRES_DB:-glamping_db}"
DB_OWNER="${POSTGRES_USER:-glamping_owner}"

if [ "$AUTO_CONFIRM" != "true" ]; then
  read -r -p "УВАГА: буде перезаписано БД '${DB_NAME}' із файлу '${BACKUP_FILE}'. Продовжити? [y/N] " REPLY
  case "$REPLY" in
    [yY]|[yY][eE][sS]) ;;
    *)
      echo "Скасовано."
      exit 0
      ;;
  esac
fi

echo "Зупинка backend для безпечного відновлення БД '${DB_NAME}'..."
docker compose stop backend >/dev/null 2>&1 || true

echo "Очищення активних сесій до '${DB_NAME}'..."
docker compose exec -T postgres psql -U "$DB_OWNER" -d postgres -v ON_ERROR_STOP=1 -c \
  "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '${DB_NAME}' AND pid <> pg_backend_pid();" >/dev/null

echo "Відновлення з '${BACKUP_FILE}'..."
docker compose exec -T postgres pg_restore -U "$DB_OWNER" -d "$DB_NAME" --clean --if-exists < "$BACKUP_FILE"

echo "Запуск backend..."
docker compose start backend >/dev/null

echo "✅ Базу '${DB_NAME}' успішно відновлено з '${BACKUP_FILE}'."
