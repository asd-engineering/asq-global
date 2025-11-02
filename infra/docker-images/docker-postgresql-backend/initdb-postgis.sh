#!/bin/sh

set -e

# Perform all actions as $POSTGRES_USER
export PGUSER="$POSTGRES_USER"

# Create the 'template_postgis' template db
"${psql[@]}" <<- 'EOSQL'
CREATE DATABASE template_postgis;
UPDATE pg_database SET datistemplate = TRUE WHERE datname = 'template_postgis';
EOSQL

# Dev Extensions
"${psql[@]}" <<- 'EOSQL'
CREATE DATABASE powa;
EOSQL

# Load PostGIS into both template_database and $POSTGRES_DB
for DB in template_postgis "$POSTGRES_DB"; do
	echo "Loading PostGIS extensions into $DB"
	"${psql[@]}" --dbname="$DB" <<-'EOSQL'
		CREATE EXTENSION IF NOT EXISTS postgis;
		CREATE EXTENSION IF NOT EXISTS postgis_topology;
		CREATE EXTENSION IF NOT EXISTS fuzzystrmatch;
		CREATE EXTENSION IF NOT EXISTS postgis_tiger_geocoder;
EOSQL
done

# Dev Extensions
# allow_ui_connection is to fix an issue with beta version
"${psql[@]}" --dbname="powa" <<-'EOSQL'
	CREATE EXTENSION IF NOT EXISTS btree_gist;
	CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
	CREATE EXTENSION IF NOT EXISTS pg_stat_kcache;
	CREATE EXTENSION IF NOT EXISTS pg_qualstats;
	CREATE EXTENSION IF NOT EXISTS pg_wait_sampling;
	CREATE EXTENSION IF NOT EXISTS powa;
	CREATE EXTENSION IF NOT EXISTS hypopg;
	CREATE ROLE powa SUPERUSER LOGIN PASSWORD 'analyzer' ;
	ALTER TABLE public.powa_servers ADD allow_ui_connection boolean NULL DEFAULT true;
EOSQL
