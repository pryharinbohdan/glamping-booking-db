# Glamping Booking: бронювання екоглемпінгів

Клієнт-серверна система бронювання житлових одиниць заміських комплексів.
Курсова робота з дисципліни «Бази даних та інформаційні системи», ЗНУ.

## Стек

- PostgreSQL 17 (обмеження `EXCLUDE USING gist` для захисту від овербукінгу, тригер переходів статусів)
- Redis 8 (сесії, rate limit)
- FastAPI, SQLAlchemy 2.0 (async), Alembic, Argon2id
- React, TypeScript, Vite, Tailwind CSS
- Nginx (reverse proxy, статика), Docker Compose

## Запуск

1. Створити `.env` із шаблону і задати паролі (обовʼязкові змінні без дефолтів):

   ```bash
   cp .env.example .env
   ```

   Задати `POSTGRES_PASSWORD`, `POSTGRES_APP_PASSWORD`, `SEED_MANAGER_PASSWORD`.

2. Запустити систему:

   ```bash
   docker compose up -d --build
   docker compose run --rm migrate
   ```

3. Відкрити `http://localhost:8080`. Перевірка API: `http://localhost:8080/api/v1/health`.

Менеджер після seed: email з `SEED_MANAGER_EMAIL`, пароль з `SEED_MANAGER_PASSWORD`.

## Тести

```bash
docker compose up -d
docker compose run --rm --no-deps -v "$(pwd)/backend/tests:/app/tests" backend pytest -v
```

Очікується 11 тестів, усі пройдені.

## Резервні копії

```bash
./scripts/backup.sh                              # дамп у ./backups/
./scripts/restore.sh -y backups/<файл>.dump      # відновлення
```

## Дамп і SQL-приклади

- `sql/dump.sql`: структура та дані БД.
- `sql/crud_examples.sql`: CRUD, транзакції, перевірка обмежень і прав.

```bash
docker compose exec -T postgres psql -U glamping_owner -d glamping_db < sql/crud_examples.sql
```

## Структура

```
backend/    FastAPI, моделі, сервіси, Alembic-міграції, тести
frontend/   React + TypeScript
nginx/      Dockerfile і конфігурація Nginx
db/         init-roles.sh (ролі та бази PostgreSQL)
scripts/    backup.sh, restore.sh
sql/        dump.sql, crud_examples.sql
media/      зображення одиниць
```

## Документація API

Після запуску автоматична документація FastAPI доступна за адресою `http://localhost:8080/api/docs`, якщо Nginx її проксує; інакше — напряму з контейнера backend.
