#!/bin/sh

set -e

# Perform all actions as $POSTGRES_USER
export PGUSER="$POSTGRES_USER"

# Load PostGIS into both template_database and $POSTGRES_DB
for DB in template_pguint "$POSTGRES_DB"; do
    echo "Updating PGuint extension '$DB' to latest version"
    psql --dbname="$DB" -c "
        -- Upgrade PGuint (includes raster)
        CREATE EXTENSION IF NOT EXISTS uint;
        ALTER EXTENSION uint  UPDATE TO '';
    "
done
