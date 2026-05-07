#!/bin/bash
# Daily backup of the trader stack: TimescaleDB, Grafana volume, .env.
# Writes a timestamped directory under $BACKUP_ROOT and rotates so only the
# newest $KEEP directories survive.

set -euo pipefail

BACKUP_ROOT="${BACKUP_ROOT:-$HOME/backups/trader}"
KEEP="${KEEP:-7}"

ts="$(date -u +%Y-%m-%d_%H%M%S)"
dest="$BACKUP_ROOT/$ts"
mkdir -p "$dest"
chmod 700 "$dest"

log() { printf '[%s] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }

trap 'log "FAILED at line $LINENO"; exit 1' ERR

log "start → $dest"

log "pg_dump"
docker exec trader-timescaledb-1 pg_dump -U trader -Fc trader > "$dest/trader-db.dump"

log "tar trader_grafana_data"
docker run --rm \
  -v trader_grafana_data:/data:ro \
  -v "$dest":/backup \
  alpine tar czf /backup/grafana_data.tar.gz -C /data .

log "fix ownership of root-written files"
docker run --rm -v "$dest":/backup alpine \
  chown -R "$(id -u):$(id -g)" /backup

log "copy .env"
install -m 600 "$HOME/trader/.env" "$dest/env"

log "sha256"
( cd "$dest" && sha256sum trader-db.dump grafana_data.tar.gz env > SHA256SUMS )

log "rotate (keep newest $KEEP)"
find "$BACKUP_ROOT" -mindepth 1 -maxdepth 1 -type d -printf '%T@ %p\n' \
  | sort -rn \
  | awk -v k="$KEEP" 'NR>k {print $2}' \
  | xargs -r rm -rf

log "done. current backups:"
ls -1 "$BACKUP_ROOT" | sort
