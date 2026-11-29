#!/bin/bash
set -e
set -u

function create_database_if_not_exists() {
    local database=$1
    echo "  Checking/Creating database '$database'"
    local exists=$(psql -tAc "SELECT 1 FROM pg_database WHERE datname='$database'" --username "$POSTGRES_USER" --dbname "postgres")
    if [ "$exists" != '1' ]; then
        psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "postgres" <<-EOSQL
            CREATE DATABASE $database;
            GRANT ALL PRIVILEGES ON DATABASE $database TO $POSTGRES_USER;
EOSQL
    fi
}

create_database_if_not_exists n8n_db
create_database_if_not_exists litellm_db
create_database_if_not_exists litellm_cost_db
create_database_if_not_exists crewai_memory_db

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "crewai_memory_db" <<-EOSQL
    CREATE EXTENSION IF NOT EXISTS vector;
EOSQL