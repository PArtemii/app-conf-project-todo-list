#!/bin/sh
set -eu
cd "$(dirname "$0")"

tag=${1:-}
if [ "$#" -ne 1 ] || [ "${#tag}" -ne 44 ] ||
    ! printf '%s\n' "$tag" | grep -Exq 'sha-[0-9a-f]{40}'; then
    echo 'Usage: sh deploy.sh sha-<40 lowercase hexadecimal characters>' >&2
    exit 2
fi

if ! mkdir .deploy.lock 2>/dev/null; then
    echo 'Cannot acquire .deploy.lock. Check for an active deployment.' >&2
    exit 1
fi
trap 'rmdir .deploy.lock' EXIT
trap 'exit 1' HUP INT TERM

previous=$(sed -n 's/^APP_TAG=//p' .env)
domain=$(sed -n 's/^DOMAIN=//p' .env)
bind=$(sed -n 's/^PROXY_BIND=//p' .env)
if [ -z "$previous" ] || [ -z "$domain" ]; then
    echo 'Set APP_TAG and DOMAIN in deploy/.env before running this script.' >&2
    exit 2
fi
if [ -z "$bind" ] || [ "$bind" = '0.0.0.0' ]; then
    bind=127.0.0.1
fi

APP_TAG="$tag" docker compose pull app
if ! APP_TAG="$tag" docker compose up -d --wait --wait-timeout 120 app; then
    echo "Container did not become healthy. Rollback: sh deploy.sh $previous" >&2
    exit 1
fi

set -- --silent --show-error --output /dev/null --write-out '%{http_code}' \
    --max-time 5 --resolve "$domain:443:$bind"
if [ "$(sed -n 's/^CURL_INSECURE=//p' .env)" = '1' ]; then
    echo 'TLS certificate verification disabled for this local check.'
    set -- "$@" --insecure
fi

attempt=1
while :; do
    code=$(curl "$@" "https://$domain/health") || code=000
    if [ "$code" = '200' ]; then
        break
    fi
    if [ "$attempt" -eq 15 ]; then
        echo "HTTPS /health returned $code. Rollback: sh deploy.sh $previous" >&2
        exit 1
    fi
    sleep 2
    attempt=$((attempt + 1))
done

# Keep the last confirmed tag in .env until both health checks pass.
umask 077
next_env=$(mktemp .env.XXXXXX)
trap 'rm -f -- "$next_env"; rmdir .deploy.lock' EXIT
sed "s/^APP_TAG=.*/APP_TAG=$tag/" .env > "$next_env"
mv -f -- "$next_env" .env
printf 'Previous: %s\nCurrent: %s, HTTPS /health: %s\n' "$previous" "$tag" "$code"
