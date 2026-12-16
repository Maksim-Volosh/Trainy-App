#!/usr/bin/env bash
# Replace the database with a backup: scripts/restore.sh backups/auto-....dump
# Everything recorded after the backup is lost, so it asks first.
set -euo pipefail
cd "$(dirname "$0")/.."

file=${1:-}
if [[ ! -f $file ]]; then
  echo "Usage: scripts/restore.sh backups/<file>.dump[.gpg]" >&2
  ls -1t backups/*.dump 2>/dev/null | head -n 5 >&2 || true
  exit 1
fi
# An encrypted backup is opened with the private key, which must be in your gpg keyring.
if [[ $file == *.gpg ]]; then
  plain=$(mktemp)
  trap 'rm -f "$plain"' EXIT
  gpg --decrypt --output "$plain" "$file"
  file=$plain
fi
read -r -p "Replace the current data with $file? Type yes: " answer
[[ $answer == yes ]] || exit 1

docker compose stop api bot backup
# The state before restoring is kept too.
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' \
  >"backups/before-restore-$(date +%Y-%m-%d_%H%M%S).dump"
docker compose exec -T db sh -c \
  'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --single-transaction' \
  <"$file"
docker compose up -d
echo "Restored from $file"
