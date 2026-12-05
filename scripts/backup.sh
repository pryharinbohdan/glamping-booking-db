#!/usr/bin/env bash
set -euo pipefail

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

DB_NAME="${POSTGRES_DB:-glamping_db}"
DB_OWNER="${POSTGRES_USER:-glamping_owner}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP_FILE="${BACKUP_DIR}/${DB_NAME}_${TIMESTAMP}.dump"

mkdir -p "$BACKUP_DIR"

echo "Створення резервної копії БД '${DB_NAME}' (формат custom -Fc)..."
docker compose exec -T postgres pg_dump -U "$DB_OWNER" -d "$DB_NAME" -Fc > "$BACKUP_FILE"

if [ ! -s "$BACKUP_FILE" ]; then
  echo "Помилка: файл бекапу порожній (${BACKUP_FILE})." >&2
  rm -f "$BACKUP_FILE"
  exit 1
fi

SIZE_BYTES="$(wc -c < "$BACKUP_FILE" | tr -d ' ')"
echo "✅ Бекап збережено: ${BACKUP_FILE} (${SIZE_BYTES} байт)"
