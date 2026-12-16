#!/bin/sh
# Runs in the backup container: one dump every 3 days, the newest $KEEP are kept.
# With a public key in /backup-key/public.asc the dump is encrypted for it and the plain file is
# removed: only the owner of the private key (kept off this computer) can read the copy.
set -eu

KEY=/backup-key/public.asc

while true; do
  # Checked every hour, so a computer that was off catches up soon after it starts.
  if [ -z "$(find /backups -name 'auto-*' -mmin -4320 | head -n 1)" ]; then
    file=/backups/auto-$(date +%Y-%m-%d_%H%M).dump
    if pg_dump --format=custom --file="$file.part"; then
      if [ -f "$KEY" ]; then
        home=$(mktemp -d)
        if gpg --homedir "$home" --batch --quiet --import "$KEY" &&
          gpg --homedir "$home" --batch --quiet --trust-model always --recipient-file "$KEY" \
            --output "$file.gpg.part" --encrypt "$file.part"; then
          mv "$file.gpg.part" "$file.gpg"
          rm -f "$file.part"
          file="$file.gpg"
        else
          echo "backup encryption failed" >&2
          rm -f "$file.part" "$file.gpg.part"
          rm -rf "$home"
          sleep 3600
          continue
        fi
        rm -rf "$home"
      else
        mv "$file.part" "$file"
      fi
      # The container runs as root; give the file to the owner of the folder.
      chown --reference=/backups "$file"
      ls -1t /backups/auto-* | tail -n +"$((KEEP + 1))" | xargs -r rm --
      echo "backup saved"
    else
      rm -f "$file.part"
      echo "backup failed" >&2
    fi
  fi
  sleep 3600
done
