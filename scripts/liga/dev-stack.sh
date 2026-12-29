#!/usr/bin/env bash
# Local debug stack for the Liga-DI / Liga-BSL connectors, from the prebuilt images
# (OM_SERVER_IMAGE / OM_INGESTION_IMAGE, default ligadatainc/openmetadata-{server,ingestion}:2.1.2-liga.1).
#
#   OpenMetadata server   Docker, :8585 (UI included), JDWP :5005 — or on the host from VS Code (`deps`)
#   OpenSearch            Docker, :9200
#   Ingestion runner      Docker, Airflow :8080 (Test Connection, Browse, agents)
#   Databases             the host's Postgres named by OPENMETADATA_POSTGRESQL_URL in .env.local
#                         (OpenMetadata) plus an `airflow_dev` database on the same server
#
# Every value comes from .env.local; a mapped name (DB_HOST, AIRFLOW_DB, OM_SERVER_IMAGE, ...)
# set in .env.local wins over the derived default.
#
# Usage: scripts/liga/dev-stack.sh <command>
#   up              whole stack in Docker: OpenSearch, runner, migrate, server
#   deps            OpenSearch + runner only; run the server from VS Code "OM server (Liga dev)"
#   restart-runner  restart the runner (after a live-code change to Test Connection / Browse)
#   status          show what is up
#   logs [service]  follow logs (default: openmetadata-server and ingestion)
#   down [-v]       stop the containers (-v also drops OpenSearch / DAG volumes)
#   env             write .vscode/om-dev.env (the VS Code launch envFile)
#   db              create the airflow_dev database when it is missing (up/deps do this)
#   ui              run the UI dev server on :3000 (live UI code, proxies to :8585)
# LIGA_LIVE_CODE=1 mounts this tree's Liga connector code into the runner (docker-compose-liga-dev.code.yml).
# LIGA_KERBEROS=1 mounts the LDP krb5.conf and keytab (LDPCATO_KRB5_CONF / LDPCATO_KEYTAB) into the runner.
# Or `source scripts/liga/dev-stack.sh` to export the environment into the current shell.

LIGA_REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
LIGA_ENV_SOURCE="${LIGA_ENV_SOURCE:-${LIGA_REPO_ROOT}/.env.local}"
LIGA_VSCODE_ENV="${LIGA_REPO_ROOT}/.vscode/om-dev.env"
LIGA_COMPOSE=(docker compose -f "${LIGA_REPO_ROOT}/docker/development/docker-compose-liga-dev.yml")
if [ "${LIGA_LIVE_CODE:-0}" = "1" ]; then
  LIGA_COMPOSE+=(-f "${LIGA_REPO_ROOT}/docker/development/docker-compose-liga-dev.code.yml")
fi
if [ "${LIGA_KERBEROS:-0}" = "1" ]; then
  LIGA_COMPOSE+=(-f "${LIGA_REPO_ROOT}/docker/development/docker-compose-liga-dev.kerberos.yml")
fi

# Parses .env.local without shell expansion (passwords may hold $, !, quotes) and prints either
# shell exports or a VS Code envFile.
liga_render_env() {
  python3 - "$LIGA_REPO_ROOT" "$LIGA_ENV_SOURCE" "$1" <<'PY'
import os
import re
import shlex
import sys
from urllib.parse import unquote, urlsplit

repo, source, mode = sys.argv[1:4]
values = {}
with open(source, encoding="utf-8") as env_file:
    for raw in env_file:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = line.removeprefix("export ").strip()
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        else:
            value = re.split(r"\s+#", value, maxsplit=1)[0]
        values[key] = value

url = values.get("OPENMETADATA_POSTGRESQL_URL")
if not url:
    sys.exit(f"OPENMETADATA_POSTGRESQL_URL is not set in {source}")
pg = urlsplit(url.replace("jdbc:", "", 1))
user = values.get("OPENMETADATA_POSTGRESQL_USER") or unquote(pg.username or "")
password = values.get("OPENMETADATA_POSTGRESQL_PASSWORD") or unquote(pg.password or "")
host, port = pg.hostname or "localhost", str(pg.port or 5432)
# containers reach a Postgres published on the host through host.docker.internal
container_host = "host.docker.internal" if host in ("127.0.0.1", "localhost") else host

poc_root = values.get("LIGA_POC_ROOT") or os.path.join(os.path.dirname(repo), "ligameta-poc")
def folder(name, fallback):
    path = values.get(name) or fallback
    return path if os.path.isabs(path) else os.path.normpath(os.path.join(poc_root, path))

derived = {
    "DB_DRIVER_CLASS": "org.postgresql.Driver",
    "DB_SCHEME": "postgresql",
    "DB_HOST": host,
    "DB_PORT": port,
    "OM_DATABASE": pg.path.lstrip("/") or "openmetadata_db",
    "DB_USER": user,
    "DB_USER_PASSWORD": password,
    "DB_PARAMS": "allowPublicKeyRetrieval=true&useSSL=false&serverTimezone=UTC",
    "SEARCH_TYPE": "opensearch",
    "ELASTICSEARCH_HOST": "localhost",
    "ELASTICSEARCH_PORT": "9200",
    "ELASTICSEARCH_SCHEME": "http",
    "ELASTICSEARCH_USER": "",
    "ELASTICSEARCH_PASSWORD": "",
    "PIPELINE_SERVICE_CLIENT_ENDPOINT": "http://localhost:8080",
    # the URL the runner (in Docker) uses to call back into the server on the host
    "SERVER_HOST_API_URL": "http://host.docker.internal:8585/api",
    "AIRFLOW_USERNAME": "admin",
    "AIRFLOW_PASSWORD": "admin",
    "OM_CONTAINER_DB_HOST": container_host,
    "AIRFLOW_DB_HOST": container_host,
    "AIRFLOW_DB_PORT": port,
    "AIRFLOW_DB": "airflow_dev",
    "AIRFLOW_DB_USER": user,
    "AIRFLOW_DB_PASSWORD": password,
    "LIGA_DSL_DIR": folder("DSL_PIPELINE_FOLDER", "dsllineage/dsls"),
    "LIGA_BSL_DIR": folder("BSL_PIPELINE_FOLDER", "bsllineage/bsls"),
}
for key, value in derived.items():
    values.setdefault(key, value)
# Kerberos files of the LDP cluster (paths relative to the POC repo, like the DSL folders)
for name, target in (("LDPCATO_KRB5_CONF", "LIGA_KRB5_CONF_FILE"), ("LDPCATO_KEYTAB", "LIGA_KEYTAB_FILE")):
    if values.get(name):
        values.setdefault(target, folder(name, ""))

for key, value in values.items():
    if mode == "shell":
        print(f"export {key}={shlex.quote(value)}")
    elif "\n" not in value:
        print(f"{key}={value}")
PY
}

liga_export_env() {
  local exports
  exports="$(liga_render_env shell)" || return 1
  eval "$exports"
}

liga_write_vscode_env() {
  mkdir -p "$(dirname "$LIGA_VSCODE_ENV")"
  (umask 077 && liga_render_env vscode >"$LIGA_VSCODE_ENV")
  echo "wrote $LIGA_VSCODE_ENV (git-ignored)"
}

liga_psql() {
  docker run --rm -i --add-host=host.docker.internal:host-gateway -e PGPASSWORD="$AIRFLOW_DB_PASSWORD" \
    postgres:16-alpine psql -h "$AIRFLOW_DB_HOST" -p "$AIRFLOW_DB_PORT" -U "$AIRFLOW_DB_USER" -d postgres -v ON_ERROR_STOP=1 "$@"
}

liga_create_airflow_db() {
  if [ "$(liga_psql -tAc "SELECT 1 FROM pg_database WHERE datname = '${AIRFLOW_DB}'")" = "1" ]; then
    echo "database ${AIRFLOW_DB} exists"
  else
    liga_psql -c "CREATE DATABASE \"${AIRFLOW_DB}\"" && echo "created database ${AIRFLOW_DB}"
  fi
}

# Ubuntu's cmdtest package also installs a `yarn`; use the first one that is Yarn 1.x.
liga_yarn() {
  local candidate
  for candidate in "$(npm prefix -g 2>/dev/null)/bin/yarn" $(which -a yarn 2>/dev/null); do
    if [ -x "$candidate" ] && [[ "$("$candidate" -v 2>/dev/null)" == 1.* ]]; then
      echo "$candidate"
      return 0
    fi
  done
  echo "Yarn 1.x not found: npm install -g yarn" >&2
  return 1
}

liga_status() {
  "${LIGA_COMPOSE[@]}" --profile server ps
  local name url
  for name in server:http://localhost:8585/api/v1/system/version opensearch:http://localhost:9200 \
    runner:http://localhost:8080/api/v2/monitor/health ui:http://localhost:3000; do
    url="${name#*:}"
    printf '%-11s %s -> %s\n' "${name%%:*}" "$url" "$(curl -s -m 3 -o /dev/null -w '%{http_code}' "$url" || true)"
  done
}

liga_main() {
  set -euo pipefail
  cd "$LIGA_REPO_ROOT"
  liga_export_env
  case "${1:-}" in
    up) liga_create_airflow_db && "${LIGA_COMPOSE[@]}" --profile server up -d ;;
    deps) liga_create_airflow_db && liga_write_vscode_env && "${LIGA_COMPOSE[@]}" up -d opensearch ingestion ;;
    restart-runner) "${LIGA_COMPOSE[@]}" restart ingestion ;;
    status) liga_status ;;
    logs)
      shift
      [ $# -gt 0 ] || set -- openmetadata-server ingestion
      "${LIGA_COMPOSE[@]}" --profile server logs -f --tail 200 "$@"
      ;;
    down) shift; "${LIGA_COMPOSE[@]}" --profile server down "$@" ;;
    env) liga_write_vscode_env ;;
    db) liga_create_airflow_db ;;
    ui)
      # the UI's engines field requires the Node pinned in .nvmrc
      cd openmetadata-ui/src/main/resources/ui
      local nvm_node="${NVM_DIR:-$HOME/.nvm}/versions/node/$(cat .nvmrc 2>/dev/null)/bin"
      [ -d "$nvm_node" ] && export PATH="$nvm_node:$PATH"
      "$(liga_yarn)" start
      ;;
    *) sed -n '2,26p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 2 ;;
  esac
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  liga_main "$@"
else
  liga_export_env && echo "Liga dev environment exported (DB ${DB_HOST}:${DB_PORT}/${OM_DATABASE})"
fi
