#!/usr/bin/env sh
set -eu

BASE_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"

if [ -f "$BASE_DIR/.env" ]; then
  DB_PASSWORD="$(grep '^DB_PASSWORD=' "$BASE_DIR/.env" | tail -n 1 | cut -d '=' -f 2- || true)"
fi

SA_PASSWORD="${DB_PASSWORD:-Strong!Passw0rd2026}"

sqlcmd -S localhost,1433 -U sa -P "$SA_PASSWORD" -C -i "$BASE_DIR/database/schema.sql"
sqlcmd -S localhost,1433 -U sa -P "$SA_PASSWORD" -C -i "$BASE_DIR/database/seed_data.sql"
sqlcmd -S localhost,1433 -U sa -P "$SA_PASSWORD" -C -i "$BASE_DIR/database/stored_procedures.sql"

echo "Local Chatbot database is ready."
