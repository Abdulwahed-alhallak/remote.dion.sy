#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVER_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_DIR="$SERVER_DIR/backups/$STAMP"

mkdir -p "$OUT_DIR"
chmod 700 "$SERVER_DIR/backups" "$OUT_DIR"

# Preserve Ed25519 keypair + WAL-safe SQLite backups
if [ -d "$SERVER_DIR/data/server" ]; then
  mkdir -p "$OUT_DIR/server"
  for kf in id_ed25519 id_ed25519.pub; do
    if [ -f "$SERVER_DIR/data/server/$kf" ]; then
      cp -a "$SERVER_DIR/data/server/$kf" "$OUT_DIR/server/$kf"
    fi
  done
  for db in "$SERVER_DIR/data/server"/*.sqlite3 "$SERVER_DIR/data/server"/*.db; do
    [ -f "$db" ] || continue
    name="$(basename "$db")"
    if command -v sqlite3 >/dev/null 2>&1; then
      sqlite3 "$db" ".backup '$OUT_DIR/server/$name'"
    else
      cp -a "$db" "$OUT_DIR/server/$name"
      [ -f "${db}-wal" ] && cp -a "${db}-wal" "$OUT_DIR/server/${name}-wal"
      [ -f "${db}-shm" ] && cp -a "${db}-shm" "$OUT_DIR/server/${name}-shm"
    fi
  done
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

ARCHIVE="$SERVER_DIR/backups/dion-remote-$STAMP.tar.gz"
tar -czf "$ARCHIVE" -C "$SERVER_DIR/backups" "$STAMP"
rm -rf "$OUT_DIR"
chmod 600 "$ARCHIVE"

# Retain 14 days of archives to avoid disk/inode growth
find "$SERVER_DIR/backups" -maxdepth 1 -name 'dion-remote-*.tar.gz' -type f -mtime +14 -delete
echo "Backup saved: $ARCHIVE"
