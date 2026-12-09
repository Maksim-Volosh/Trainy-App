#!/usr/bin/env bash
# Open the local app to Telegram: start a free cloudflared tunnel, save its address
# to .env and (re)start the stack. `dev_tunnel.sh stop` closes the tunnel.
set -euo pipefail
cd "$(dirname "$0")/.."

pid_file=.tunnel.pid
log_file=tunnel.log

stop_tunnel() {
  if [[ -f $pid_file ]]; then
    pid=$(cat "$pid_file")
    # The PID may have been reused after a reboot.
    if [[ $(ps -o comm= -p "$pid" || true) == cloudflared ]]; then
      kill "$pid"
    fi
    rm "$pid_file"
  fi
}

stop_tunnel
[[ ${1:-} == stop ]] && exit 0

setsid nohup cloudflared tunnel --no-autoupdate --url http://localhost:8000 >"$log_file" 2>&1 </dev/null &
echo $! >"$pid_file"

url=
for _ in $(seq 30); do
  url=$(grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' "$log_file" | head -n1 || true)
  [[ -n $url ]] && break
  sleep 1
done
if [[ -z $url ]]; then
  echo "No tunnel address, see $log_file" >&2
  exit 1
fi

if grep -q '^WEBAPP_URL=' .env; then
  sed -i "s|^WEBAPP_URL=.*|WEBAPP_URL=$url|" .env
else
  printf '\nWEBAPP_URL=%s\n' "$url" >>.env
fi

docker compose up -d --build
echo "Tunnel is up, address saved to .env"
