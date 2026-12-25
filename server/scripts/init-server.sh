#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVER_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
ENV_FILE="$SERVER_DIR/.env"

mkdir -p "$SERVER_DIR/data/server" "$SERVER_DIR/data/api" "$SERVER_DIR/backups"

if [ ! -f "$ENV_FILE" ]; then
  if ! command -v openssl >/dev/null 2>&1; then
    echo "ERROR: openssl is required to generate RUSTDESK_API_JWT_KEY." >&2
    exit 1
  fi
  JWT_KEY="$(openssl rand -hex 32)"
  cp "$SERVER_DIR/.env.example" "$ENV_FILE"
  sed -i "s|CHANGE_ME_GENERATE_WITH_INIT_SCRIPT|$JWT_KEY|" "$ENV_FILE"
  chmod 600 "$ENV_FILE"
  echo "Created server/.env with a generated JWT key (permissions 600)."
fi

cd "$SERVER_DIR"
docker compose up -d hbbr hbbs

echo "Waiting for Ed25519 key generation..."
for i in $(seq 1 30); do
  if [ -s "$SERVER_DIR/data/server/id_ed25519.pub" ]; then
    break
  fi
  sleep 1
done

if [ ! -s "$SERVER_DIR/data/server/id_ed25519.pub" ]; then
  echo "ERROR: id_ed25519.pub was not created. Check 'docker compose logs hbbs'." >&2
  exit 1
fi

docker compose up -d api
if [ "${1:-}" = "--with-caddy" ]; then
  docker compose --profile standalone-tls up -d caddy
fi

PUB_KEY="$(tr -d '\r\n' < "$SERVER_DIR/data/server/id_ed25519.pub")"
echo ""
echo "=== Dion Remote Server Ready ==="
echo "Public Key (set as GitHub Actions variable DION_RS_PUB_KEY):"
echo "$PUB_KEY"
echo ""
echo "Firewall ports required:"
echo "  80/tcp, 443/tcp (portal + API + WebSocket fallback)"
echo "  21115/tcp, 21116/tcp, 21116/udp (ID/rendezvous)"
echo "  21117/tcp (relay)"
echo "  Keep 21114, 21118, 21119 bound to localhost only."
echo ""
echo "Next: inspect initial admin password once with:"
echo "  docker compose logs api | grep -i -E 'admin|password' | tail -n 10"
echo "Change that password immediately after signing in to /_admin/."
