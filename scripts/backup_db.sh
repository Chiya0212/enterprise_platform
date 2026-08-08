#!/usr/bin/env bash
set -euo pipefail
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
pg_dump "${DATABASE_URL:?set DATABASE_URL}" | gzip > "backup-${STAMP}.sql.gz"
echo "wrote backup-${STAMP}.sql.gz"
