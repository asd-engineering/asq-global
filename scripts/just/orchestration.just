# Orchestration Module
# Multi-service workflows and setup commands

_orch_root := justfile_directory()

# ============================================================================
# ENVIRONMENT SETUP
# ============================================================================

# Initialize environment files (local/.env for safekeeping, .env for orchestration)
env-setup:
    #!/usr/bin/env bash
    set -euo pipefail

    # Step 1: Create local/.env for safekeeping if it doesn't exist
    if [ ! -f local/.env ]; then
        if [ ! -f local/.env.example ]; then
            echo "❌ local/.env.example not found!"
            exit 1
        fi
        cp local/.env.example local/.env
        echo "✅ Created local/.env from template (for safekeeping)"
    else
        echo "ℹ️  local/.env already exists (keeping existing)"
    fi

    # Step 2: Copy local/.env to root .env for Just orchestration
    cp local/.env .env
    echo "✅ Copied local/.env → .env (for Just orchestration)"
    echo ""
    echo "📝 IMPORTANT: Edit local/.env and replace placeholder values with real credentials:"
    echo "   - Database passwords"
    echo "   - API keys (Postmark, Spryng SMS, Google, Stream, etc.)"
    echo "   - OAuth secrets (Facebook, Google, LinkedIn)"
    echo "   - Service tokens (Storyblok, Sentry, Rookout, etc.)"
    echo ""
    echo "   vim local/.env    # or use your preferred editor"
    echo "   just env-sync     # Then sync to root .env"

# Sync local/.env to root .env (copy credentials from safekeeping to working file)
env-sync:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ ! -f local/.env ]; then
        echo "❌ local/.env not found! Run: just env-setup"
        exit 1
    fi
    cp local/.env .env
    echo "✅ Synced local/.env → .env"
    echo ""
    echo "All Just commands and Docker Compose will now use updated credentials"

# Validate that required environment variables are set in local/.env
env-validate:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ ! -f local/.env ]; then
        echo "❌ local/.env not found! Run: just env-setup"
        exit 1
    fi
    echo "🔍 Validating required environment variables..."
    MISSING=0
    # Critical credentials that must be set
    REQUIRED_VARS=(
        "POSTGRES_PASSWORD"
        "ACCESS_TOKEN_KEY"
        "REFRESH_TOKEN_KEY"
        "POSTMARK_API_KEY"
        "SPRYNGSMS_API_KEY"
    )
    for var in "${REQUIRED_VARS[@]}"; do
        if ! grep -q "^${var}=" local/.env || grep -q "^${var}=your-.*-here" local/.env || grep -q "^${var}=$" local/.env; then
            echo "  ❌ $var is not set or using placeholder value"
            MISSING=1
        else
            echo "  ✅ $var is set"
        fi
    done
    if [ $MISSING -eq 1 ]; then
        echo ""
        echo "❌ Some required variables are missing or using placeholder values"
        echo "   Edit local/.env and set real values"
        exit 1
    fi
    echo ""
    echo "✅ All required environment variables are set"

# Show current environment configuration summary
env-info:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ ! -f local/.env ]; then
        echo "❌ local/.env not found! Run: just env-setup"
        exit 1
    fi
    echo "📋 Environment Configuration Summary"
    echo "===================================="
    echo ""
    echo "Database:"
    grep "^POSTGRES_" local/.env | sed 's/=.*/=***/' || echo "  Not configured"
    echo ""
    echo "Redis:"
    grep "^REDIS_" local/.env | head -3 || echo "  Not configured"
    echo ""
    echo "APIs:"
    grep -E "^(POSTMARK|SPRYNGSMS|GOOGLE_MAPS|STREAM)_API" local/.env | sed 's/=.*/=***/' || echo "  Not configured"
    echo ""
    echo "Environment:"
    grep -E "^(NODE_ENV|DEBUG|TEST_MODE|ENV_CONFIG)=" local/.env || echo "  Not configured"

# ============================================================================
# SETUP WORKFLOWS
# ============================================================================

# Complete development environment setup from scratch
dev-setup:
    @echo "🚀 Setting up ASQ Global development environment..."
    @echo ""
    @echo "Step 1: Setting up environment variables..."
    just env-setup
    @echo ""
    @echo "Step 2: Installing Python 3.11..."
    just backend-install-python
    @echo ""
    @echo "Step 3: Installing pipenv..."
    just backend-install-pipenv
    @echo ""
    @echo "Step 4: Installing dbmate..."
    just backend-install-dbmate
    @echo ""
    @echo "Step 5: Setting up backend config..."
    just backend-setup-config
    @echo ""
    @echo "Step 6: Preparing Docker data directories..."
    just backend-init-local-docker
    @echo ""
    @echo "Step 7: Installing backend dependencies..."
    just backend-pipenv-install
    @echo ""
    @echo "Step 8: Installing frontend dependencies..."
    just frontend-install
    @echo ""
    @echo "✅ Development environment setup complete!"
    @echo ""
    @echo "Next steps:"
    @echo "  1. Edit local/.env and set your credentials"
    @echo "  2. Start services: just start-all"
    @echo "  3. Setup database: just db-wait && just db-setup-pytest && just db-mock"
    @echo "  4. Run tests: just test-quick"

# Setup all Python services (backend, message-engine, psychopomp)
setup-python-services:
    @echo "🐍 Setting up Python services..."
    just backend-install-python
    just backend-install-pipenv
    just backend-pipenv-install
    @echo "✅ Python services ready"

# Quick setup for running services (assumes Python already installed)
setup-quick:
    @echo "⚡ Quick setup..."
    just backend-pipenv-install
    just frontend-install
    @echo "✅ Quick setup complete"

# ============================================================================
# BUILD WORKFLOWS
# ============================================================================

# Build all Docker images
build-all:
    @echo "🏗️  Building all Docker images..."
    just docker-build-all
    just message-engine-build
    just psychopomp-build
    @echo "✅ All images built"

# Build specific service
build SERVICE:
    @echo "🏗️  Building {{SERVICE}}..."
    just docker-build {{SERVICE}}

# ============================================================================
# START/STOP WORKFLOWS
# ============================================================================

# Start entire stack (infrastructure + all services)
start-all:
    @echo "🚀 Starting entire ASQ Global stack..."
    just docker-up-all
    @echo "✅ All services started"
    @echo ""
    @echo "Services running:"
    @echo "  - Frontend:   http://localhost:3000"
    @echo "  - Backend:    http://localhost:8000"
    @echo "  - GraphQL:    http://localhost:8000/graphql"
    @echo "  - Postgres:   localhost:5432"
    @echo "  - Redis:      localhost:6379"
    @echo "  - Mailcatcher: http://localhost:1080"

# Stop all services
stop-all:
    @echo "🛑 Stopping all services..."
    just docker-down
    @echo "✅ All services stopped"

# Restart all services
restart-all:
    @echo "🔄 Restarting all services..."
    just docker-restart-all
    @echo "✅ All services restarted"

# Start development environment (infrastructure + backend services)
start-dev:
    @echo "🚀 Starting development environment..."
    just docker-up-backend
    @echo "✅ Development services started"

# ============================================================================
# DATABASE WORKFLOWS
# ============================================================================

# Complete database setup (for fresh start)
db-full-setup:
    @echo "🗄️  Setting up database with test data..."
    just db-wait
    just db-setup-pytest
    just db-mock
    @echo "✅ Database ready with test data"

# Reset database and reload test data
db-refresh:
    @echo "🔄 Refreshing database..."
    just db-reset
    just db-mock
    @echo "✅ Database refreshed"

# ============================================================================
# TESTING WORKFLOWS
# ============================================================================

# Note: test-all and test-quick are defined in testing.just

# Full CI simulation (all tests + linting)
ci-full:
    @echo "🤖 Running full CI simulation..."
    @echo ""
    @echo "Step 1: Linting backend..."
    just backend-lint
    @echo ""
    @echo "Step 2: Running backend tests..."
    just test-backend
    @echo ""
    @echo "Step 3: Linting frontend..."
    just frontend-lint
    @echo ""
    @echo "Step 4: Building frontend..."
    just frontend-build
    @echo ""
    @echo "✅ CI simulation complete"

# ============================================================================
# CLEANUP WORKFLOWS
# ============================================================================

# Clean all build artifacts and caches
clean-all:
    @echo "🧹 Cleaning all build artifacts..."
    just backend-clean-pyc
    just docker-prune
    @echo "✅ Cleanup complete"

# Nuclear option: stop everything, clean everything
clean-nuclear:
    @echo "☢️  Nuclear cleanup: stopping and removing everything..."
    just stop-all
    just docker-down-clean
    just clean-all
    @echo "✅ Nuclear cleanup complete"

# ============================================================================
# LOGS
# ============================================================================

# Follow logs from all application services
logs-all:
    just docker-logs

# Follow logs from specific service stack
logs-backend:
    just docker-logs-backend

logs-frontend:
    just docker-logs-frontend

# ============================================================================
# HEALTH CHECK
# ============================================================================

# Comprehensive health check for all services
healthcheck:
    #!/usr/bin/env bash
    set -euo pipefail

    echo "╔══════════════════════════════════════════════════════════════════════════╗"
    echo "║                    ASQ GLOBAL HEALTH CHECK MATRIX                        ║"
    echo "╚══════════════════════════════════════════════════════════════════════════╝"
    echo ""

    # Color codes
    GREEN='\033[0;32m'
    RED='\033[0;31m'
    YELLOW='\033[1;33m'
    NC='\033[0m' # No Color

    # Track overall health
    ALL_HEALTHY=0

    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "INFRASTRUCTURE SERVICES"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # PostgreSQL
    echo -n "PostgreSQL (postgres_local)         "
    if docker exec postgres_local pg_isready -U legion -h localhost > /dev/null 2>&1; then
        echo -e "${GREEN}✓ HEALTHY${NC} - Port 5432 ready"
    else
        echo -e "${RED}✗ UNHEALTHY${NC} - Database not ready"
        ALL_HEALTHY=1
        docker logs postgres_local 2>&1 | tail -5 | sed 's/^/  └─ /'
    fi

    # Redis
    echo -n "Redis (redis_local)                  "
    if docker exec redis_local redis-cli ping > /dev/null 2>&1; then
        echo -e "${GREEN}✓ HEALTHY${NC} - Responding to PING"
    else
        echo -e "${RED}✗ UNHEALTHY${NC} - Not responding"
        ALL_HEALTHY=1
    fi

    # NATS
    echo -n "NATS (nats_local)                    "
    if docker exec nats_local wget -q -O- http://localhost:8222/healthz > /dev/null 2>&1; then
        echo -e "${GREEN}✓ HEALTHY${NC} - HTTP healthz OK"
    else
        echo -e "${RED}✗ UNHEALTHY${NC} - Health endpoint failed"
        ALL_HEALTHY=1
    fi

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "APPLICATION SERVICES"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # Backend
    echo -n "Backend (backend)                    "
    # Backend doesn't have /health endpoint, check if server is responding
    if curl -sv http://localhost:8000/health 2>&1 | grep -qi "aiohttp"; then
        echo -e "${GREEN}✓ HEALTHY${NC} - Server responding on port 8000"
    elif docker logs backend 2>&1 | tail -100 | grep -qi "aiohttp.*Server"; then
        echo -e "${GREEN}✓ HEALTHY${NC} - Server started successfully"
    elif docker ps --filter "name=backend" --filter "status=running" | grep -q backend; then
        BACKEND_ERRORS=$(docker logs backend 2>&1 | grep -iE "(connection refused|authentication failed)" | tail -3)
        if [ ! -z "$BACKEND_ERRORS" ]; then
            echo -e "${RED}✗ UNHEALTHY${NC} - Database connection issues"
            echo "$BACKEND_ERRORS" | sed 's/^/  └─ ERROR: /'
            ALL_HEALTHY=1
        else
            echo -e "${YELLOW}⚠ STARTING${NC} - Container running, initializing..."
        fi
    else
        echo -e "${RED}✗ UNHEALTHY${NC} - Container not running"
        ALL_HEALTHY=1
    fi

    # Frontend
    echo -n "Frontend (frontend)                  "
    if curl -sf http://localhost:3000 > /dev/null 2>&1; then
        echo -e "${GREEN}✓ HEALTHY${NC} - HTTP 200 on port 3000"
    elif docker ps --filter "name=frontend" --filter "status=running" | grep -q frontend; then
        echo -e "${YELLOW}⚠ STARTING${NC} - Container running, endpoint not ready"
        FRONTEND_ERRORS=$(docker logs frontend 2>&1 | grep -iE "(error|fatal|exception|parameter not set)" | tail -3)
        if [ ! -z "$FRONTEND_ERRORS" ]; then
            echo "$FRONTEND_ERRORS" | sed 's/^/  └─ ERROR: /'
            ALL_HEALTHY=1
        fi
    else
        echo -e "${RED}✗ UNHEALTHY${NC} - Container not running"
        ALL_HEALTHY=1
    fi

    # Message Engine
    echo -n "Message Engine (message_engine)      "
    if docker logs message_engine 2>&1 | grep -qE "(successfully subscribed|Executing the task)"; then
        echo -e "${GREEN}✓ HEALTHY${NC} - NATS subscribed and processing tasks"
    elif docker ps --filter "name=message_engine" --filter "status=running" | grep -q message_engine; then
        # Check for critical errors only (not locale warnings)
        MSG_ERRORS=$(docker logs message_engine 2>&1 | grep -iE "(fatal|exception|connection.*failed)" | grep -v "locale" | tail -3)
        if [ ! -z "$MSG_ERRORS" ]; then
            echo -e "${RED}✗ UNHEALTHY${NC} - Critical errors detected"
            echo "$MSG_ERRORS" | sed 's/^/  └─ ERROR: /'
            ALL_HEALTHY=1
        else
            echo -e "${GREEN}✓ HEALTHY${NC} - Container running (locale warnings are non-critical)"
        fi
    else
        echo -e "${RED}✗ UNHEALTHY${NC} - Container not running"
        ALL_HEALTHY=1
    fi

    # Psychopomp
    echo -n "Psychopomp (psychopomp)              "
    if curl -sf http://localhost:8080/health > /dev/null 2>&1; then
        echo -e "${GREEN}✓ HEALTHY${NC} - HTTP 200 on /health"
    elif docker logs psychopomp 2>&1 | grep -q "Application startup complete"; then
        echo -e "${GREEN}✓ HEALTHY${NC} - Startup complete"
    elif docker ps --filter "name=psychopomp" --filter "status=running" | grep -q psychopomp; then
        echo -e "${YELLOW}⚠ STARTING${NC} - Container running"
    else
        echo -e "${RED}✗ UNHEALTHY${NC} - Container not running"
        ALL_HEALTHY=1
    fi

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "DEVELOPMENT TOOLS"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # Mailcatcher
    echo -n "Mailcatcher (mailcatcher)            "
    if curl -sf http://localhost:1080 > /dev/null 2>&1; then
        echo -e "${GREEN}✓ HEALTHY${NC} - HTTP 200 on port 1080"
    else
        echo -e "${YELLOW}⚠ OPTIONAL${NC} - Not responding (development only)"
    fi

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    if [ $ALL_HEALTHY -eq 0 ]; then
        echo -e "${GREEN}✓✓✓ ALL CRITICAL SERVICES HEALTHY ✓✓✓${NC}"
        exit 0
    else
        echo -e "${RED}✗✗✗ SOME SERVICES UNHEALTHY - CHECK ERRORS ABOVE ✗✗✗${NC}"
        exit 1
    fi

# ============================================================================
# HELP
# ============================================================================

# Show orchestration commands
orchestration-help:
    @echo "🎼 Orchestration Commands"
    @echo "========================="
    @echo ""
    @echo "Environment Management:"
    @echo "  just env-setup                # Initialize local/.env and .env"
    @echo "  just env-sync                 # Sync local/.env → .env (after editing)"
    @echo "  just env-validate             # Validate required variables are set"
    @echo "  just env-info                 # Show environment configuration summary"
    @echo ""
    @echo "Setup Workflows:"
    @echo "  just dev-setup                # Complete first-time setup"
    @echo "  just setup-python-services    # Setup Python services only"
    @echo "  just setup-quick              # Quick setup (assumes Python installed)"
    @echo ""
    @echo "Build Workflows:"
    @echo "  just build-all                # Build all Docker images"
    @echo "  just build SERVICE            # Build specific service"
    @echo ""
    @echo "Start/Stop Workflows:"
    @echo "  just start-all                # Start entire stack"
    @echo "  just start-dev                # Start development services"
    @echo "  just stop-all                 # Stop all services"
    @echo "  just restart-all              # Restart all services"
    @echo ""
    @echo "Database Workflows:"
    @echo "  just db-full-setup            # Setup database with test data"
    @echo "  just db-refresh               # Reset and reload test data"
    @echo ""
    @echo "Testing Workflows:"
    @echo "  just test-all                 # Run all tests"
    @echo "  just test-quick               # Quick tests (unit only)"
    @echo "  just ci-full                  # Full CI simulation"
    @echo ""
    @echo "Cleanup Workflows:"
    @echo "  just clean-all                # Clean build artifacts"
    @echo "  just clean-nuclear            # Stop and clean everything"
    @echo ""
    @echo "Logs:"
    @echo "  just logs-all                 # Follow all service logs"
    @echo "  just logs-backend             # Follow backend logs"
    @echo "  just logs-frontend            # Follow frontend logs"
