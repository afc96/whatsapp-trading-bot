#!/usr/bin/env sh
set -eu

CONTAINER_NAME="chatbot-mssql"

if [ -f .env ]; then
  # Reuse the same password the Flask app will read, keeping local setup reproducible.
  DB_PASSWORD="$(grep '^DB_PASSWORD=' .env | tail -n 1 | cut -d '=' -f 2- || true)"
fi

SA_PASSWORD="${DB_PASSWORD:-Strong!Passw0rd2026}"

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not running. Open Docker Desktop first, then run this script again."
  exit 1
fi

if docker ps -a --format '{{.Names}}' | grep -qx "$CONTAINER_NAME"; then
  echo "Starting existing SQL Server container: $CONTAINER_NAME"
  docker start "$CONTAINER_NAME" >/dev/null
else
  echo "Creating SQL Server container: $CONTAINER_NAME"
  docker run \
    --name "$CONTAINER_NAME" \
    -e ACCEPT_EULA=Y \
    -e MSSQL_SA_PASSWORD="$SA_PASSWORD" \
    -p 1433:1433 \
    -d mcr.microsoft.com/mssql/server:2022-latest >/dev/null
fi

echo "Waiting for SQL Server to accept connections..."
sleep 25

echo "SQL Server container is running on localhost,1433"
echo "User: sa"
echo "Password: $SA_PASSWORD"
