#!/bin/bash

set -e
set -u

function create_database_if_not_exists() {
    local database=$1
    echo "  Checking/Creating database '$database'"
    
    # Check if database exists
    local exists=$(psql -tAc "SELECT 1 FROM pg_database WHERE datname='$database'" --username "$POSTGRES_USER" --dbname "postgres")

    if [ "$exists" != '1' ]; then
        echo "  Database '$database' does not exist. Creating..."
        psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "postgres" <<-EOSQL
            CREATE DATABASE $database;
            GRANT ALL PRIVILEGES ON DATABASE $database TO $POSTGRES_USER;
EOSQL
    else
        echo "  Database '$database' already exists. Skipping."
    fi
}

create_database_if_not_exists n8ndb
create_database_if_not_exists litellm_db
create_database_if_not_exists litellm_cost_db
