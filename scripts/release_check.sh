#!/usr/bin/env bash
# Release check on a COPY of the live database (the live one is only read):
#   1. the copy is migrated to the head of both alembic trees,
#   2. the current code starts and writes (workout, sets, limits, superset, coach settings),
#   3. the API is restarted and reads everything back, then writes again.
# With OLD_REF=<git ref> (a tag, a commit, origin/main) the code of that ref starts in step 3
# instead, which shows whether going back to that version reads the migrated data. Since main
# and experimental were merged, an old ref may not know new values (for example a record type),
# so a failure there means "restore the dump" (scripts/restore.sh), not a bug of the script.
# Run from anywhere; needs the compose db and .venv.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
copy=trainy_rollback_test_db
tree=/tmp/trainy-old
exp_port=8002
old_port=8003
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
    echo "RELEASE CHECK OK"
  else
    echo "RELEASE CHECK FAILED at: $step (logs in $work)" >&2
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

if [[ -n ${OLD_REF:-} ]]; then
  step="3: worktree of $OLD_REF"
  rm -rf "$tree"
  git worktree prune
  git worktree add --quiet --detach "$tree" "$OLD_REF"
  created_tree=1
fi

BOT_TOKEN=$(env_value BOT_TOKEN)
POSTGRES_PASSWORD=$(env_value POSTGRES_PASSWORD)
POSTGRES_USER=$(env_value POSTGRES_USER)
POSTGRES_USER=${POSTGRES_USER:-trainy}
export BOT_TOKEN POSTGRES_PASSWORD POSTGRES_USER
export POSTGRES_HOST=localhost POSTGRES_PORT=5433 POSTGRES_DB=$copy

step="4: migrate the copy to the head of both trees"
(cd backend && "$root/.venv/bin/alembic" upgrade head &&
  "$root/.venv/bin/alembic" -c alembic_exp.ini upgrade head) >"$work/migrate.log" 2>&1

ROLLBACK_TELEGRAM_ID=$(db "psql -U \"\$POSTGRES_USER\" -d $copy -Atc 'SELECT telegram_id FROM users ORDER BY id LIMIT 1'")
export ROLLBACK_TELEGRAM_ID ALLOWED_TELEGRAM_IDS=$ROLLBACK_TELEGRAM_ID

step="5: the current code writes"
start_api "$root/backend" $exp_port
scenario experimental $exp_port

step="6: restart, read it all back and write again"
for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null && wait "$pid" 2>/dev/null || true; done
pids=()
if [[ -n ${OLD_REF:-} ]]; then
  (cd "$tree/backend" && "$root/.venv/bin/alembic" upgrade head) >"$work/migrate-old.log" 2>&1
  start_api "$tree/backend" $old_port
  scenario main $old_port
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null && wait "$pid" 2>/dev/null || true; done
  pids=()
  start_api "$root/backend" $exp_port
else
  start_api "$root/backend" $exp_port
  scenario main $exp_port
fi

step="7: the current code again"
scenario back $exp_port
