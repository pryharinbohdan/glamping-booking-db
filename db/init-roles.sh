#!/bin/sh
set -eu

MAIN_DB="${POSTGRES_DB:-glamping_db}"
TEST_DB="${POSTGRES_TEST_DB:-glamping_test}"
OWNER_USER="${POSTGRES_USER:-glamping_owner}"
APP_USER="${POSTGRES_APP_USER:-glamping_app}"
APP_PASSWORD="${POSTGRES_APP_PASSWORD:-glamping_app_secret_change_me}"

psql -v ON_ERROR_STOP=1 \
  --username "$OWNER_USER" \
  --dbname "postgres" \
  -v app_user="$APP_USER" \
  -v app_password="$APP_PASSWORD" \
  -v owner_user="$OWNER_USER" \
  -v main_db="$MAIN_DB" \
  -v test_db="$TEST_DB" <<-'EOSQL'
SELECT format(
  'CREATE ROLE %I WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT',
  :'app_user',
  :'app_password'
)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'app_user')
\gexec

SELECT format('CREATE DATABASE %I OWNER %I', :'main_db', :'owner_user')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'main_db')
\gexec

SELECT format('CREATE DATABASE %I OWNER %I', :'test_db', :'owner_user')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'test_db')
\gexec

SELECT format('GRANT CONNECT ON DATABASE %I TO %I', :'main_db', :'app_user')
\gexec

SELECT format('GRANT CONNECT ON DATABASE %I TO %I', :'test_db', :'app_user')
\gexec
EOSQL

for db in "$MAIN_DB" "$TEST_DB"; do
  psql -v ON_ERROR_STOP=1 \
    --username "$OWNER_USER" \
    --dbname "$db" \
    -v app_user="$APP_USER" <<-'EOSQL'
CREATE EXTENSION IF NOT EXISTS btree_gist;
SELECT format('GRANT USAGE ON SCHEMA public TO %I', :'app_user')
\gexec
EOSQL
done
