# Database Module
# Database operations and migration commands
# NOTE: Uses Docker-based PostgreSQL (postgres_local container)

_db_root := justfile_directory()
_db_backend_dir := _db_root + "/apps/backend"
_db_backend_backend_dir := _db_backend_dir + "/backend"
_db_scripts_dir := _db_backend_backend_dir + "/db/scripts"
_dbmgm_dir := _db_backend_dir + "/dbmgm"
_local_bin := _db_root + "/local/bin"
_dbmate_exe := _local_bin + "/dbmate"
_docker_dir := _db_root + "/docker"

# Database configuration
db_name := env_var_or_default('DATABASE', 'postgres')
db_url := env_var_or_default('DATABASE_URL', 'postgres://legion:password@127.0.0.1:5432/postgres?sslmode=disable')
pg_password := env_var_or_default('PGPASSWORD', 'password')
db_schema := env_var_or_default('SCHEMA', 'asq')
pg_user := env_var_or_default('PGUSER', 'legion')

# Docker postgres service name (when using Docker-based postgres)
_postgres_service := "postgres"

# ============================================================================
# CORE DATABASE OPERATIONS
# ============================================================================

# Connect to PostgreSQL database with psql (via Docker)
db-connect:
    cd "{{_docker_dir}}" && docker compose exec {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}}

# Create a new database migration
db-migrate msg:
    cd "{{_db_backend_dir}}/backend" && DATABASE_URL={{db_url}} "{{_dbmate_exe}}" new "{{msg}}"

# Rollback the last migration
db-rollback:
    cd "{{_db_backend_dir}}/backend" && DATABASE_URL={{db_url}} "{{_dbmate_exe}}" --no-dump-schema rollback

# Run all pending migrations
db-up:
    cd "{{_db_backend_dir}}/backend" && DATABASE_URL={{db_url}} "{{_dbmate_exe}}" --migrations-table {{db_schema}}.schema_migrations --no-dump-schema up

# Drop all database objects (tables, functions, types, etc.)
db-drop:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{_docker_dir}}"
    cat "{{_db_scripts_dir}}/db/sql/psql_drop_all.sql" | docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}}

# Truncate all tables in the database
db-truncate:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{_docker_dir}}"
    cat "{{_db_scripts_dir}}/db/sql/psql_truncate_all.sql" | docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}}

# Wait for database to be ready
db-wait:
    cd "{{_db_backend_dir}}/backend" && DATABASE_URL={{db_url}} "{{_dbmate_exe}}" wait

# Check if database exists
db-exist:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{_docker_dir}}"
    if docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}} -lqt | cut -d \| -f 1 | grep -qw {{db_name}}; then
        echo "✅ Database '{{db_name}}' exists"
        exit 0
    else
        echo "❌ Database '{{db_name}}' does not exist"
        exit 1
    fi

# ============================================================================
# DATABASE SETUP
# ============================================================================

# Create system tables (functions, types, etc.)
db-system:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{_docker_dir}}"
    cat "{{_db_scripts_dir}}/db/sql/psql_system_tables.sql" | docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}}

# Full database setup (migrations + system tables + venue/geo mock data)
db-setup: db-up
    @echo "Setting up system tables..."
    cd "{{_docker_dir}}" && cat "{{_db_scripts_dir}}/db/sql/psql_system_tables.sql" | docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}}
    @echo "Loading venue mock data..."
    cd "{{_docker_dir}}" && cat "{{_db_scripts_dir}}/db/sql/psql_ext_venue_mock.sql" | docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}} > /dev/null
    @echo "Loading geo mock data..."
    cd "{{_docker_dir}}" && cat "{{_db_scripts_dir}}/db/sql/psql_ext_geo_mock.sql" | docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}} > /dev/null
    @echo "✅ Database setup complete"

# Setup database for pytest tests (same as db-setup)
db-setup-pytest: db-up
    @echo "Setting up database for pytest..."
    cd "{{_docker_dir}}" && cat "{{_db_scripts_dir}}/db/sql/psql_system_tables.sql" | docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}}
    @echo "Loading venue mock data..."
    cd "{{_docker_dir}}" && cat "{{_db_scripts_dir}}/db/sql/psql_ext_venue_mock.sql" | docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}} > /dev/null
    @echo "Loading geo mock data..."
    cd "{{_docker_dir}}" && cat "{{_db_scripts_dir}}/db/sql/psql_ext_geo_mock.sql" | docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}} > /dev/null
    @echo "✅ Database ready for pytest"

# Reset database (drop all objects and recreate from scratch)
db-reset: db-drop
    @echo "Resetting database..."
    just db-setup
    @echo "✅ Database reset complete"

# ============================================================================
# DATA OPERATIONS
# ============================================================================

# Generate mock/test data using data generator script
db-mock:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "Generating mock data..."
    cd "{{_docker_dir}}"
    cat "{{_db_scripts_dir}}/db/sql/psql_data_generator.sql" | docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}} -P pager=off -q -E -x -1 ON_ERROR_STOP=1
    echo "✅ Mock data generated"

# Dump database to file
db-dump:
    #!/usr/bin/env bash
    set -euo pipefail
    mkdir -p "{{_dbmgm_dir}}"
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    DUMP_FILE="{{_dbmgm_dir}}/asq_${TIMESTAMP}.sql"
    echo "📦 Dumping database to: $DUMP_FILE"
    cd "{{_docker_dir}}"
    docker compose exec -T {{_postgres_service}} pg_dump -U {{pg_user}} -d {{db_name}} -n {{db_schema}} -Fc -Z6 > "$DUMP_FILE"
    echo "✅ Database dumped successfully"
    echo "File: $DUMP_FILE"

# Restore database from dump file (requires dbmgm/asq.sql)
db-restore: db-truncate
    #!/usr/bin/env bash
    set -euo pipefail
    if [ ! -f "{{_dbmgm_dir}}/asq.sql" ]; then
        echo "❌ Error: Dump file not found at {{_dbmgm_dir}}/asq.sql"
        echo "Please create a dump first with: just db-dump"
        exit 1
    fi
    echo "📥 Restoring database from: {{_dbmgm_dir}}/asq.sql"
    cd "{{_docker_dir}}"
    cat "{{_dbmgm_dir}}/asq.sql" | docker compose exec -T {{_postgres_service}} pg_restore -U {{pg_user}} -d {{db_name}} --disable-triggers --data-only
    echo "✅ Database restored successfully"

# Download and restore external database backup from Google Drive
db-ext-restore: db-truncate
    #!/usr/bin/env bash
    set -euo pipefail
    mkdir -p "{{_dbmgm_dir}}"
    echo "📥 Downloading external backup from Google Drive..."
    wget --no-check-certificate 'https://docs.google.com/uc?export=download&id=17an2sKAzm-6xzdcmnpdV8avQTU3zg6aj' -O "{{_dbmgm_dir}}/asq.sql"
    echo "📥 Restoring database..."
    cd "{{_docker_dir}}"
    cat "{{_dbmgm_dir}}/asq.sql" | docker compose exec -T {{_postgres_service}} pg_restore -U {{pg_user}} -d {{db_name}} --disable-triggers --data-only
    rm -rf "{{_dbmgm_dir}}"
    echo "✅ External database restored successfully"

# ============================================================================
# UTILITIES
# ============================================================================

# Show database information
db-info:
    @echo "Database Configuration"
    @echo "======================"
    @echo "Database Name: {{db_name}}"
    @echo "Database URL:  {{db_url}}"
    @echo "Schema:        {{db_schema}}"
    @echo "Container:     {{_postgres_service}}"
    @echo ""
    @echo "Checking connection..."
    @cd "{{_docker_dir}}" && docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}} -c "SELECT version();" -t | head -1 || echo "❌ Cannot connect to database"

# Show database size and table statistics
db-stats:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "Database Statistics"
    echo "==================="
    cd "{{_docker_dir}}"
    docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}} -c "SELECT schemaname as schema, relname as table, pg_size_pretty(pg_total_relation_size(schemaname||'.'||relname)) as size, n_live_tup as rows FROM pg_stat_user_tables WHERE schemaname = '{{db_schema}}' ORDER BY pg_total_relation_size(schemaname||'.'||relname) DESC LIMIT 20;"

# List all migrations
db-migrations:
    @echo "Applied Migrations"
    @echo "=================="
    @cd "{{_db_backend_dir}}/backend" && ls -la db/migrations/ | tail -n +4

# Show migration status
db-status:
    @echo "Migration Status"
    @echo "================"
    @cd "{{_docker_dir}}" && docker compose exec -T {{_postgres_service}} psql -U {{pg_user}} -d {{db_name}} -c "SELECT * FROM {{db_schema}}.schema_migrations ORDER BY version DESC LIMIT 10;" 2>/dev/null || echo "⚠️  Schema migrations table not found (run 'just db-up' first)"

# Clean database management directory
db-clean:
    @echo "🧹 Cleaning database management directory..."
    rm -rf "{{_dbmgm_dir}}"
    @echo "✅ Cleaned"

# Show database help
db-help:
    @echo "🗄️  Database Commands"
    @echo "====================="
    @echo ""
    @echo "Core Operations:"
    @echo "  just db-connect           # Connect to database with psql"
    @echo "  just db-up                # Run pending migrations"
    @echo "  just db-migrate 'name'    # Create new migration"
    @echo "  just db-rollback          # Rollback last migration"
    @echo "  just db-wait              # Wait for database to be ready"
    @echo ""
    @echo "Setup & Reset:"
    @echo "  just db-setup             # Full setup (migrations + system + mock)"
    @echo "  just db-setup-pytest      # Setup for pytest tests"
    @echo "  just db-reset             # Drop all and recreate"
    @echo "  just db-drop              # Drop all objects"
    @echo "  just db-truncate          # Truncate all tables"
    @echo ""
    @echo "Data Operations:"
    @echo "  just db-mock              # Generate mock/test data"
    @echo "  just db-dump              # Dump database to file"
    @echo "  just db-restore           # Restore from dump"
    @echo "  just db-ext-restore       # Restore from external backup"
    @echo ""
    @echo "Utilities:"
    @echo "  just db-info              # Show database info"
    @echo "  just db-stats             # Show table statistics"
    @echo "  just db-status            # Show migration status"
    @echo "  just db-migrations        # List all migrations"
    @echo "  just db-exist             # Check if database exists"
    @echo "  just db-clean             # Clean temp files"
    @echo ""
    @echo "Quick Workflows:"
    @echo "  just db-wait && just db-setup    # Wait then setup"
    @echo "  just db-reset && just db-mock    # Fresh DB with data"
