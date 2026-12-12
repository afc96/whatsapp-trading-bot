#!/usr/bin/env sh
set -eu
umask 077
BASE_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
name=chatbot-mssql

if ! docker info >/dev/null 2>&1; then
  echo "Start Docker and retry." >&2
  exit 1
fi

if docker container inspect "$name" >/dev/null 2>&1; then
  binding=$(docker inspect --format '{{json (index .HostConfig.PortBindings "1433/tcp")}}' "$name")
  if [ "$binding" != '[{"HostIp":"127.0.0.1","HostPort":"1433"}]' ]; then
    echo "Unexpected SQL port binding. Preserve any data and migrate this container to loopback first." >&2
    exit 1
  fi
  MSSQL_SA_PASSWORD=$(python3 "$BASE_DIR/scripts/local_db.py" existing)
  docker start "$name" >/dev/null
else
  MSSQL_SA_PASSWORD=$(python3 "$BASE_DIR/scripts/local_db.py" new)
  export MSSQL_SA_PASSWORD
  docker run --name "$name" -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD \
    -p 127.0.0.1:1433:1433 -d mcr.microsoft.com/mssql/server:2022-latest >/dev/null
fi

SQLCMDPASSWORD=$MSSQL_SA_PASSWORD
export SQLCMDPASSWORD
unset MSSQL_SA_PASSWORD
attempt=0
while [ "$attempt" -lt 30 ]; do
  if docker exec -e SQLCMDPASSWORD "$name" /opt/mssql-tools18/bin/sqlcmd \
      -S localhost -U sa -C -b -l 2 -Q 'SELECT 1' >/dev/null 2>&1; then
    echo "SQL Server is ready on 127.0.0.1,1433."
    exit 0
  fi
  attempt=$((attempt + 1))
  sleep 2
done
echo "SQL Server did not become ready. Check the container and local credentials." >&2
exit 1
