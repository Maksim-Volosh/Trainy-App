#!/usr/bin/env bash
# Proves on a copy of the live database that going back to `main` is safe:
# experimental migrates and writes, `main` starts and reads, experimental returns.
# The live database is only read. Run from anywhere; needs the compose db and .venv.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
copy=trainy_rollback_test_db
tree=/tmp/trainy-main
exp_port=8002
main_port=8003
work=$(mktemp -d)
pids=()
created_tree=
step="start"

db() { docker compose exec -T db sh -c "$1"; }

cleanup() {
  status=$?
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null && wait "$pid" 2>/dev/null || true; done
  db "dropdb -U \"\$POSTGRES_USER\" --force --if-exists $copy" || true
  [[ -z $created_tree ]] || git worktree remove --force "$tree" || true
  if [[ $status == 0 ]]; then
    rm -rf "$work"
    echo "ROLLBACK OK"
  else
    echo "ROLLBACK FAILED at: $step (logs in $work)" >&2
  fi
}

# The value of a key in .env, never printed.
env_value() {
  local value
  value=$(grep -E "^$1=" .env | tail -n 1 | cut -d= -f2-) || return 0
  value=${value%\"} && value=${value#\"}
  value=${value%\'} && value=${value#\'}
  printf '%s' "$value"
}

start_api() { # <backend dir> <port>
  if curl -s -o /dev/null "127.0.0.1:$2/api/health"; then
    echo "port $2 is already in use" >&2
    return 1
  fi
  (cd "$1" && exec "$root/.venv/bin/python" -m uvicorn app.main:app --port "$2") \
    >"$work/api-$2.log" 2>&1 &
  pids+=($!)
  curl -s -o /dev/null --retry 30 --retry-delay 1 --retry-connrefused "127.0.0.1:$2/api/health"
}

scenario() { # <phase> <port>
  "$root/.venv/bin/python" backend/scripts/rollback_scenario.py \
    "$1" "http://127.0.0.1:$2" "$work/state.json"
}

trap cleanup EXIT

step="1: dump of the live database (read only)"
mkdir -p backups
dump=backups/rollback-src-$(date +%Y-%m-%d_%H%M%S).dump
db 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' >"$dump"

step="2: restore the copy"
db "dropdb -U \"\$POSTGRES_USER\" --force --if-exists $copy"
db "createdb -U \"\$POSTGRES_USER\" $copy"
db "pg_restore -U \"\$POSTGRES_USER\" -d $copy --no-owner" <"$dump"

step="3: worktree of main"
if [[ ! -d $tree ]]; then
  git worktree add --quiet "$tree" main
  created_tree=1
fi

BOT_TOKEN=$(env_value BOT_TOKEN)
POSTGRES_PASSWORD=$(env_value POSTGRES_PASSWORD)
POSTGRES_USER=$(env_value POSTGRES_USER)
POSTGRES_USER=${POSTGRES_USER:-trainy}
export BOT_TOKEN POSTGRES_PASSWORD POSTGRES_USER
export POSTGRES_HOST=localhost POSTGRES_PORT=5433 POSTGRES_DB=$copy

step="4: migrate the copy with experimental"
(cd backend && "$root/.venv/bin/alembic" upgrade head &&
  "$root/.venv/bin/alembic" -c alembic_exp.ini upgrade head) >"$work/migrate.log" 2>&1

ROLLBACK_TELEGRAM_ID=$(db "psql -U \"\$POSTGRES_USER\" -d $copy -Atc 'SELECT telegram_id FROM users ORDER BY id LIMIT 1'")
export ROLLBACK_TELEGRAM_ID ALLOWED_TELEGRAM_IDS=$ROLLBACK_TELEGRAM_ID

step="5: experimental writes"
start_api "$root/backend" $exp_port
scenario experimental $exp_port

step="6: main migrates, reads and saves"
(cd "$tree/backend" && "$root/.venv/bin/alembic" upgrade head) >"$work/migrate-main.log" 2>&1
start_api "$tree/backend" $main_port
scenario main $main_port

step="7: experimental again"
scenario back $exp_port
