_docker_root := justfile_directory()
docker_dir := _docker_root + "/docker"
env_file := _docker_root + "/.env"

# ============================================================================
# CORE DOCKER OPERATIONS
# ============================================================================

# Launch entire ASQ Global ecosystem
docker-up-all:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile all up -d

# Launch specific profile (infrastructure, messaging, backend, frontend, analytics, devtools, all)
docker-up profile:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile {{profile}} up -d

# Stop all Docker services
docker-down:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile all down

# Stop all services and remove volumes (clean slate)
docker-down-clean:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile all down -v --remove-orphans

# Restart all services
docker-restart-all:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile all restart

# Restart specific service
docker-restart service:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" restart {{service}}

# ============================================================================
# PROFILE-SPECIFIC OPERATIONS
# ============================================================================

# Start infrastructure services only (postgres, redis, nats)
docker-up-infrastructure:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile infrastructure up -d

# Start messaging services (infrastructure + message_engine)
docker-up-messaging:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile messaging up -d

# Start backend services (infrastructure + messaging + backend)
docker-up-backend:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile backend up -d

# Start frontend services (full stack including frontend)
docker-up-frontend:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile frontend up -d

# Start analytics services (infrastructure + messaging + psychopomp)
docker-up-analytics:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile analytics up -d

# Start development tools (mailcatcher, cypress)
docker-up-devtools:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile devtools up -d

# ============================================================================
# BUILD OPERATIONS
# ============================================================================

# Build all Docker images
docker-build-all:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile all build

# Build specific service
docker-build service:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" build {{service}}

# Build with no cache
docker-build-clean service:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" build --no-cache {{service}}

# Pull latest images from registry
docker-pull:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" pull

# ============================================================================
# LOGS AND MONITORING
# ============================================================================

# View logs for all services (follow mode)
docker-logs:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile all logs -f

# View logs for specific service (follow mode)
docker-log service:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" logs -f {{service}}

# View logs for specific service (last N lines)
docker-log-tail service lines="100":
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" logs --tail={{lines}} {{service}}

# Show status of all services
docker-ps:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" ps --all

# Show detailed status with health
docker-status:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" ps --all --format json | jq -r '.[] | "\(.Name): \(.State) (Health: \(.Health))"'

# ============================================================================
# EXEC AND SHELL ACCESS
# ============================================================================

# Execute command in service
docker-exec service *args:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec {{service}} {{args}}

# Open shell in backend container
docker-shell-backend:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec backend bash

# Open shell in frontend container
docker-shell-frontend:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec frontend sh

# Open shell in postgres container
docker-shell-postgres:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec postgres bash

# Open psql in postgres container
docker-psql:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec postgres psql -U legion -d postgres

# Open redis-cli in redis container
docker-redis-cli:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec redis redis-cli

# ============================================================================
# MAINTENANCE OPERATIONS
# ============================================================================

# Validate docker-compose configuration
docker-config:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" config

# Show docker compose --env-file "{{env_file}}" version and info
docker-version:
    docker compose --env-file "{{env_file}}" version
    docker version

# Clean up dangling images and volumes
docker-prune:
    docker system prune -f
    docker volume prune -f

# Clean up everything (images, containers, volumes, networks)
docker-prune-all:
    docker system prune -a -f --volumes

# Reset entire Docker environment (stop, clean, rebuild, start)
docker-reset:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "🔄 Stopping all services..."
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile all down -v --remove-orphans
    echo "🧹 Cleaning up Docker resources..."
    docker system prune -f
    echo "🏗️  Rebuilding images..."
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" build
    echo "🚀 Starting all services..."
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" --profile all up -d
    echo "✅ Reset complete!"

# Show Docker disk usage
docker-disk-usage:
    docker system df -v

# ============================================================================
# DATABASE OPERATIONS
# ============================================================================

# Backup postgres database
docker-db-backup filename="backup":
    #!/usr/bin/env bash
    set -euo pipefail
    BACKUP_FILE="{{filename}}_$(date +%Y%m%d_%H%M%S).sql"
    echo "📦 Creating database backup: $BACKUP_FILE"
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec -T postgres pg_dump -U legion -d postgres > "$BACKUP_FILE"
    echo "✅ Backup saved to: $BACKUP_FILE"

# Restore postgres database from backup
docker-db-restore filename:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ ! -f "{{filename}}" ]; then
        echo "❌ Error: Backup file not found: {{filename}}"
        exit 1
    fi
    echo "⚠️  This will overwrite the current database!"
    read -p "Continue? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "📥 Restoring database from: {{filename}}"
        cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec -T postgres psql -U legion -d postgres < "{{filename}}"
        echo "✅ Database restored successfully"
    else
        echo "❌ Restore cancelled"
    fi

# Run database migrations
docker-db-migrate:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec backend bash -c "cd backend && dbmate up"

# Rollback last migration
docker-db-rollback:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec backend bash -c "cd backend && dbmate down"

# Create new migration
docker-db-migration name:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec backend bash -c "cd backend && dbmate new {{name}}"

# ============================================================================
# HEALTH CHECKS
# ============================================================================

# Check health of all services
docker-health:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "🏥 Checking service health..."
    echo "================================"

    # Check postgres
    if cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec -T postgres pg_isready -U legion > /dev/null 2>&1; then
        echo "✅ postgres: healthy"
    else
        echo "❌ postgres: unhealthy"
    fi

    # Check redis
    if cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec -T redis redis-cli ping > /dev/null 2>&1; then
        echo "✅ redis: healthy"
    else
        echo "❌ redis: unhealthy"
    fi

    # Check nats
    if cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec -T nats wget -q -O- http://localhost:8222/healthz > /dev/null 2>&1; then
        echo "✅ nats: healthy"
    else
        echo "❌ nats: unhealthy"
    fi

    # Check backend
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "✅ backend: healthy"
    else
        echo "❌ backend: unhealthy or not running"
    fi

    # Check frontend
    if curl -s http://localhost:3000 > /dev/null 2>&1; then
        echo "✅ frontend: healthy"
    else
        echo "❌ frontend: unhealthy or not running"
    fi

    echo "================================"

# Wait for service to be healthy
docker-wait-healthy service timeout="60":
    #!/usr/bin/env bash
    set -euo pipefail
    echo "⏳ Waiting for {{service}} to be healthy (timeout: {{timeout}}s)..."
    SECONDS=0
    while [ $SECONDS -lt {{timeout}} ]; do
        if cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" ps {{service}} | grep -q "healthy"; then
            echo "✅ {{service}} is healthy"
            exit 0
        fi
        sleep 2
    done
    echo "❌ Timeout waiting for {{service}} to be healthy"
    exit 1

# ============================================================================
# DEVELOPMENT HELPERS
# ============================================================================

# Follow backend logs
docker-logs-backend:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" logs -f backend

# Follow frontend logs
docker-logs-frontend:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" logs -f frontend

# Follow message engine logs
docker-logs-message-engine:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" logs -f message_engine

# Follow all application logs (backend, frontend, message_engine)
docker-logs-app:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" logs -f backend frontend message_engine

# Show environment variables for service
docker-env service:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" exec {{service}} env | sort

# Inspect service configuration
docker-inspect service:
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" config --services
    cd "{{docker_dir}}" && docker compose --env-file "{{env_file}}" config | grep -A 50 "{{service}}:"

# ============================================================================
# NETWORK OPERATIONS
# ============================================================================

# List all Docker networks
docker-networks:
    docker network ls

# Inspect ASQ network
docker-network-inspect:
    docker network inspect docker_asq-network || echo "Network not found"

# Show containers on ASQ network
docker-network-containers:
    docker network inspect docker_asq-network -f '{{{{range .Containers}}}}{{{{.Name}}}}: {{{{.IPv4Address}}}}{{{{println}}}}{{{{end}}}}'

# ============================================================================
# VOLUME OPERATIONS
# ============================================================================

# List all Docker volumes
docker-volumes:
    docker volume ls

# Inspect postgres volume
docker-volume-postgres:
    docker volume inspect docker_postgres-data

# Inspect redis volume
docker-volume-redis:
    docker volume inspect docker_redis-data

# Backup all volumes
docker-volumes-backup:
    #!/usr/bin/env bash
    set -euo pipefail
    BACKUP_DIR="docker_volumes_backup_$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$BACKUP_DIR"
    echo "📦 Backing up volumes to: $BACKUP_DIR"
    docker run --rm -v docker_postgres-data:/data -v "$PWD/$BACKUP_DIR":/backup alpine tar czf /backup/postgres-data.tar.gz -C /data .
    docker run --rm -v docker_redis-data:/data -v "$PWD/$BACKUP_DIR":/backup alpine tar czf /backup/redis-data.tar.gz -C /data .
    echo "✅ Volumes backed up to: $BACKUP_DIR"

# ============================================================================
# CONTAINER ANALYSIS
# ============================================================================

# Analyze PostgreSQL container with container-diff
docker-container-analyze:
    #!/usr/bin/env bash
    set -euo pipefail
    if ! command -v container-diff &> /dev/null; then
        echo "❌ container-diff not found. Install from: https://github.com/GoogleContainerTools/container-diff"
        exit 1
    fi
    echo "🔍 Analyzing asq-global PostgreSQL container..."
    container-diff analyze daemon://asq-global:postgres_12.1-alpine --type=file > infra/docker-images/docker-postgresql-backend/diff_log.txt
    echo "✅ Analysis saved to: infra/docker-images/docker-postgresql-backend/diff_log.txt"

# Compare custom PostgreSQL container with official image
docker-container-diff:
    #!/usr/bin/env bash
    set -euo pipefail
    if ! command -v container-diff &> /dev/null; then
        echo "❌ container-diff not found. Install from: https://github.com/GoogleContainerTools/container-diff"
        exit 1
    fi
    echo "🔍 Comparing asq-global PostgreSQL with official postgres:12.1-alpine..."
    container-diff diff daemon://asq-global:postgres_12.1-alpine remote://postgres:12.1-alpine --type=file > infra/docker-images/docker-postgresql-backend/diff_log.txt
    echo "✅ Diff saved to: infra/docker-images/docker-postgresql-backend/diff_log.txt"

# ============================================================================
# HELP AND DOCUMENTATION
# ============================================================================

# Show available Docker commands
docker-help:
    @just --list | grep "^    docker-"

# Show quick start guide
docker-quickstart:
    @echo "🚀 ASQ Global Docker Quick Start"
    @echo "================================="
    @echo ""
    @echo "Start entire ecosystem:"
    @echo "  just docker-up-all"
    @echo ""
    @echo "Start specific profile:"
    @echo "  just docker-up-backend       # Backend + dependencies"
    @echo "  just docker-up-frontend      # Full stack"
    @echo "  just docker-up-infrastructure # Only postgres, redis, nats"
    @echo ""
    @echo "View logs:"
    @echo "  just docker-logs             # All services"
    @echo "  just docker-log backend      # Specific service"
    @echo ""
    @echo "Stop services:"
    @echo "  just docker-down             # Stop all"
    @echo "  just docker-down-clean       # Stop and remove volumes"
    @echo ""
    @echo "Maintenance:"
    @echo "  just docker-ps               # Show status"
    @echo "  just docker-health           # Check health"
    @echo "  just docker-reset            # Complete reset"
    @echo ""
    @echo "Database:"
    @echo "  just docker-psql             # Open psql shell"
    @echo "  just docker-db-migrate       # Run migrations"
    @echo ""
    @echo "For more commands: just docker-help"
    @echo "Documentation: docker/README.md"
