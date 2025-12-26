#!/bin/sh

set -e

# Perform all actions as $POSTGRES_USER
export PGUSER="$POSTGRES_USER"

# Create the 'template_pguint' template db
"${psql[@]}" <<- 'EOSQL'
CREATE DATABASE template_pguint;
UPDATE pg_database SET datistemplate = TRUE WHERE datname = 'template_pguint';
EOSQL

# Load PostGIS into both template_database and $POSTGRES_DB
for DB in template_pguint "$POSTGRES_DB"; do
	echo "Loading pguint extension into $DB"
	"${psql[@]}" --dbname="$DB" <<-'EOSQL'
		CREATE EXTENSION IF NOT EXISTS uint;
EOSQL
done
