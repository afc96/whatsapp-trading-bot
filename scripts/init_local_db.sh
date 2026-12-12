#!/usr/bin/env sh
set -eu
BASE_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
if [ "${1:-}" != "--reset-demo" ]; then
  echo "This replaces the local Chatbot tables. Use --reset-demo only for disposable data." >&2
  exit 2
fi
SQLCMDPASSWORD=$(python3 "$BASE_DIR/scripts/local_db.py" existing)
export SQLCMDPASSWORD
for sql in schema seed_data stored_procedures; do
  sqlcmd -S 127.0.0.1,1433 -U sa -C -b -i "$BASE_DIR/database/$sql.sql"
done
echo "Local Chatbot database is ready."
