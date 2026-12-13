#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v psql > /dev/null; then
  sudo apt-get update
  sudo apt-get install -y postgresql postgresql-contrib
fi
sudo service postgresql start

PASS="${DB_PASSWORD:-$(openssl rand -hex 12)}"

(cd /tmp && sudo -u postgres psql -v ON_ERROR_STOP=1 -v pass="$PASS" <<'SQL'
SELECT 'CREATE ROLE warehouse LOGIN' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'warehouse') \gexec
ALTER ROLE warehouse PASSWORD :'pass';
SELECT 'CREATE DATABASE warehouse OWNER warehouse' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'warehouse') \gexec
SELECT 'CREATE DATABASE warehouse_test OWNER warehouse' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'warehouse_test') \gexec
SQL
)

umask 077
cat > .env <<EOF
DATABASE_URL=postgresql://warehouse:${PASS}@localhost:5432/warehouse
TEST_DATABASE_URL=postgresql://warehouse:${PASS}@localhost:5432/warehouse_test
EOF

echo "Готово: роль warehouse, базы warehouse и warehouse_test созданы, параметры записаны в .env"
