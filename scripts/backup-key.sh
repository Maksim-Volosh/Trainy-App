#!/usr/bin/env bash
# One-time: make the key pair for encrypting the backups.
# The public half goes to backup-key/public.asc (safe to keep here); the private half is written
# to the file you name and must be moved OFF this computer (a password manager, a USB stick):
# without it an encrypted backup cannot be read, and with it anyone can read them.
set -euo pipefail
cd "$(dirname "$0")/.."

out=${1:-}
if [[ -z $out ]]; then
  echo "Usage: scripts/backup-key.sh <file for the private key>" >&2
  exit 1
fi
[[ ! -e $out && ! -e backup-key/public.asc ]] || { echo "A key already exists." >&2; exit 1; }

home=$(mktemp -d)
trap 'rm -rf "$home"' EXIT
gpg --homedir "$home" --batch --passphrase '' --quick-generate-key "Trainy backups" rsa4096 encrypt never
mkdir -p backup-key
gpg --homedir "$home" --armor --export "Trainy backups" >backup-key/public.asc
umask 077
gpg --homedir "$home" --batch --pinentry-mode loopback --passphrase '' --armor \
  --export-secret-keys "Trainy backups" >"$out"
echo "Public key: backup-key/public.asc. Private key: $out - move it off this computer."
echo "Then: docker compose up -d backup"
