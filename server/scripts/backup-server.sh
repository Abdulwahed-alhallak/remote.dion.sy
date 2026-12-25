#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVER_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_DIR="$SERVER_DIR/backups/$STAMP"

mkdir -p "$OUT_DIR"
chmod 700 "$SERVER_DIR/backups" "$OUT_DIR"

# Preserve Ed25519 keypair + SQLite databases safely
if [ -d "$SERVER_DIR/data/server" ]; then
  cp -a "$SERVER_DIR/data/server" "$OUT_DIR/server"
fi

if [ -d "$SERVER_DIR/data/api" ]; then
  mkdir -p "$OUT_DIR/api"
  for db in "$SERVER_DIR/data/api"/*.sqlite3 "$SERVER_DIR/data/api"/*.db; do
    [ -f "$db" ] || continue
    name="$(basename "$db")"
    if command -v sqlite3 >/dev/null 2>&1; then
      sqlite3 "$db" ".backup '$OUT_DIR/api/$name'"
    else
      cp -a "$db" "$OUT_DIR/api/$name"
    fi
  done
fi

tar -czf "$SERVER_DIR/backups/dion-remote-$STAMP.tar.gz" -C "$SERVER_DIR/backups" "$STAMP"
rm -rf "$OUT_DIR"
chmod 600 "$SERVER_DIR/backups/dion-remote-$STAMP.tar.gz"
echo "Backup saved: $SERVER_DIR/backups/dion-remote-$STAMP.tar.gz"
