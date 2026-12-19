#!/bin/sh
# Run from a terminal on the Docker host. Requires Docker Compose v2.
set -eu
cd "$(dirname "$0")"

if [ "$#" -gt 1 ]; then
    echo "Usage: sh setup.sh [--no-build]" >&2
    exit 2
fi
case "${1:-}" in
    "") build=--build ;;
    --no-build) build=--no-build ;;
    *) echo "Usage: sh setup.sh [--no-build]" >&2; exit 2 ;;
esac

docker compose version >/dev/null
docker info >/dev/null

if [ ! -e .env ]; then
    # Keep secrets out of command arguments and never replace a concurrent install.
    umask 077
    tmp=$(mktemp .env.setup.XXXXXX)
    trap 'rm -f "$tmp"' EXIT
    password=$(openssl rand -hex 24)
    secret=$(openssl rand -hex 48)
    {
        printf 'TICKET_BIND_IP=127.0.0.1\nTICKET_DB_PASSWORD=%s\n' "$password"
        printf 'DATABASE_URL=postgresql+asyncpg://admin:%s@postgres:5432/mydb\n' "$password"
        printf 'SECRET_KEY=%s\n' "$secret"
        grep -vE '^(DATABASE_URL|SECRET_KEY|TICKET_BIND_IP|TICKET_DB_PASSWORD)=' .env.example
    } > "$tmp"
    ln "$tmp" .env
    rm -f "$tmp"
    trap - EXIT
    echo "Created .env. Keep a private backup together with your database."
else
    echo "Reusing the existing .env."
    if grep -q '^SECRET_KEY=change_this_to_a_long_random_secret' .env; then
        echo "Warning: replace the example SECRET_KEY before deployment." >&2
    fi
fi

if ! docker compose up "$build" -d --wait --wait-timeout 180; then
    echo "Startup failed. Check docker compose ps and docker compose logs --tail=80 app panel postgres redis" >&2
    exit 1
fi

if ! docker compose exec app python -m create_superuser --if-needed; then
    echo "Setup incomplete. Retry with: sh setup.sh --no-build" >&2
    exit 1
fi

echo "Sign in with your staff username and password at http://127.0.0.1:9002"
echo "Remote server? From your computer run: ssh -N -L 9002:127.0.0.1:9002 USER@SERVER"
