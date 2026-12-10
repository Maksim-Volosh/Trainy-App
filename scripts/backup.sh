#!/bin/sh
# Runs in the backup container: one dump a day, the newest $KEEP are kept.
set -eu

while true; do
  # Checked every hour, so a computer that was off catches up soon after it starts.
  if [ -z "$(find /backups -name 'auto-*.dump' -mmin -1440 | head -n 1)" ]; then
    file=/backups/auto-$(date +%Y-%m-%d_%H%M).dump
    if pg_dump --format=custom --file="$file.part"; then
      mv "$file.part" "$file"
      # The container runs as root; give the file to the owner of the folder.
      chown --reference=/backups "$file"
      ls -1t /backups/auto-*.dump | tail -n +"$((KEEP + 1))" | xargs -r rm --
      echo "backup saved"
    else
      rm -f "$file.part"
      echo "backup failed" >&2
    fi
  fi
  sleep 3600
done
