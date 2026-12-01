#!/usr/bin/env bash
# First boot only (the postgres entrypoint runs this from /docker-entrypoint-initdb.d/).
# Fills the embedding model and vector width into the two SQL files, then runs them in order.
# The values come from KOVAULT_EMBED_MODEL and KOVAULT_EMBED_DIMS (see .env.example).
set -euo pipefail

sql_dir=${KOVAULT_SQL_DIR:-/kovault-sql}
model=${KOVAULT_EMBED_MODEL:-qwen3-embedding:0.6b}
dims=${KOVAULT_EMBED_DIMS:-1024}

case "$dims" in
  ''|*[!0-9]*|0*) echo "KOVAULT_EMBED_DIMS must be a positive whole number, got '$dims'" >&2; exit 1 ;;
esac
# pgvector builds an HNSW index on halfvec columns only up to 4000 numbers. A wider value would stop the schema half way.
if [ "${#dims}" -gt 4 ] || [ "$dims" -gt 4000 ]; then
  echo "KOVAULT_EMBED_DIMS must be at most 4000 (the limit of the vector index), got '$dims'" >&2; exit 1
fi
case "$model" in
  ''|*[!A-Za-z0-9._:/@-]*) echo "KOVAULT_EMBED_MODEL has characters that are not allowed: '$model'" >&2; exit 1 ;;
esac

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# 01-schema.sql keeps a plain halfvec(1024) so SQL linters can parse it; it is rewritten to the chosen width here.
for f in 01-schema.sql 02-init.sql; do
  sed -e "s|halfvec(1024)|halfvec($dims)|g" -e "s|__EMBED_DIMS__|$dims|g" -e "s|__EMBED_MODEL__|$model|g" "$sql_dir/$f" > "$work/$f"
  psql -v ON_ERROR_STOP=1 --username "${POSTGRES_USER:-kovault}" --dbname "${POSTGRES_DB:-kovault}" -f "$work/$f"
done
