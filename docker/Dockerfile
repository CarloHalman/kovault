# kovault-db image — PostgreSQL 16 + pgvector + pg_search.
#
# Base on ParadeDB, which ships pg_search AND pgvector prebuilt, so nothing is compiled here. The
# graph is a recursive CTE, so there is no Apache AGE.
FROM paradedb/paradedb:0.24.1-pg16

# First boot runs only 01-build.sh from the init folder. It fills the embedding model and width
# (KOVAULT_EMBED_MODEL, KOVAULT_EMBED_DIMS) into the two SQL files kept in /kovault-sql/, then runs
# 01-schema.sql (extensions + full schema) and 02-init.sql (settings seed) in that order.
COPY 01-schema.sql 02-init.sql /kovault-sql/
COPY 01-build.sh /docker-entrypoint-initdb.d/
