# Just Commands Reference

Complete reference for all `just` commands in the ASQ Global repository.

**Quick Start:**
```bash
just --list              # Show all available commands
just <command>           # Run a command from repository root
```

---

## Table of Contents

- [Setup & Installation](#setup--installation)
- [Database Commands](#database-commands)
- [Backend Commands](#backend-commands)
- [Frontend Commands](#frontend-commands)
- [Testing Commands](#testing-commands)
- [Docker Commands](#docker-commands)
- [Service Commands](#service-commands)
- [Locales Commands](#locales-commands)
- [Git Commands](#git-commands)
- [Orchestration Commands](#orchestration-commands)
- [Workflows](#workflows)

---

## Setup & Installation

### First-Time Setup

```bash
# Full development environment setup
just backend-install-python          # Install Python 3.11 locally
just backend-install-pipenv          # Install pipenv
just backend-install-dbmate          # Install dbmate (migrations)
just backend-setup-config            # Copy config from example
just backend-init-local-docker       # Prepare Docker data dirs (needs sudo)
just backend-pipenv-install          # Install backend dependencies
just frontend-install                # Install frontend dependencies
```

### Quick Setup

```bash
# All-in-one setup (when available)
just setup-all                       # Setup all services
```

---

## Database Commands

All database commands work with Docker-based PostgreSQL.

### Core Operations

```bash
just db-connect                      # Connect to database with psql
just db-wait                         # Wait for database to be ready
just db-up                           # Run pending migrations
just db-migrate "migration_name"     # Create new migration
just db-rollback                     # Rollback last migration
```

### Setup & Reset

```bash
just db-setup                        # Full setup (migrations + system + mock)
just db-setup-pytest                 # Setup database for pytest tests
just db-reset                        # Drop all and recreate from scratch
just db-drop                         # Drop all database objects
just db-truncate                     # Truncate all tables
just db-system                       # Create system tables only
```

### Data Operations

```bash
just db-mock                         # Generate mock/test data
just db-dump                         # Dump database to file
just db-restore                      # Restore from dump
just db-ext-restore                  # Restore from external backup
```

### Utilities

```bash
just db-info                         # Show database configuration
just db-stats                        # Show table statistics
just db-status                       # Show migration status
just db-migrations                   # List all migrations
just db-exist                        # Check if database exists
just db-clean                        # Clean temp files
just db-help                         # Show all database commands
```

### Common Workflows

```bash
# Fresh database with test data
just docker-up-infrastructure && just db-wait && just db-setup-pytest && just db-mock

# Reset and populate
just db-reset && just db-mock

# Quick setup for tests
just db-wait && just db-setup-pytest
```

---

## Backend Commands

### Python & Environment

```bash
just backend-install-python          # Install Python 3.11.6 locally
just backend-install-pipenv          # Install pipenv alongside Python
just backend-install-dbmate          # Install dbmate CLI
just backend-setup-config            # Copy config from example
just backend-init-local-docker       # Prepare Docker data directories
just backend-pipenv-install          # Install dependencies with pipenv
```

### Testing

```bash
just backend-test                    # Run pytest tests
just test-backend                    # Alias for backend-test
```

### Direct Tool Access

```bash
just python <args>                   # Run local Python 3.11
just pipenv <args>                   # Run local pipenv
just dbmate <args>                   # Run local dbmate
```

---

## Frontend Commands

### Development

```bash
just frontend-install                # Install npm dependencies
just frontend-serve                  # Start dev server (OpenAPI + Vue)
just frontend-serve-simple           # Start Vue only (no OpenAPI)
just frontend-start                  # Start in production mode (pm2)
```

### Building

```bash
just frontend-build                  # Build for production
```

### Linting

```bash
just frontend-lint                   # Run linting
```

### GraphQL Schema

```bash
just frontend-generate-schema        # Generate schema from OpenAPI
just frontend-generate-types         # Generate TypeScript types
just frontend-sync                   # Full sync (schema + types)
```

---

## Testing Commands

### Backend Tests

```bash
just test-backend                    # Run all pytest tests
just test-backend-coverage           # Run with coverage report
just test-backend-verbose            # Run with verbose output
just test-backend-debug              # Run with pdb debugger on failure
just test-backend-file <file>        # Run specific test file
just test-backend-spec <spec>        # Run specific test class/function
just test-backend-sequential <n> <test>  # Run test N times (flaky detection)
just test-backend-watch              # Watch mode (auto-rerun)
```

### Frontend Tests

```bash
just test-frontend                   # Run frontend unit tests
just test-frontend-watch             # Watch mode
```

### E2E Tests (Cypress)

```bash
just test-e2e                        # Run all E2E tests
just test-e2e-headed                 # Run with browser UI
just test-e2e-backend                # Run backend API tests only
just test-e2e-frontend               # Run frontend tests only
just test-e2e-chrome                 # Run in Chrome browser
just test-e2e-firefox                # Run in Firefox browser
just test-e2e-electron               # Run in Electron (headless)
just test-e2e-spec <spec>            # Run specific spec file
just test-e2e-open                   # Open Cypress interactive runner
```

### Performance Tests (k6)

```bash
just test-k6                         # Run k6 performance tests
just test-k6-stress                  # Run stress test
just test-k6-rest                    # Run REST API tests
just test-k6-graphql                 # Run GraphQL tests
just test-k6-custom <vus> <duration> # Custom load test
```

### Test Orchestration

```bash
just test-unit                       # All unit tests (backend + frontend)
just test-quick                      # Quick tests (no E2E)
just test-all                        # All tests (unit + E2E)
just test-full                       # Full suite (unit + E2E + performance)
just test-ci                         # CI simulation
just test-coverage                   # Run tests with coverage
```

### Test Database

```bash
just test-db-setup                   # Setup test database
just test-db-reset                   # Reset test database
just test-with-fresh-db              # Run tests with fresh database
```

### Test Utilities

```bash
just test-list                       # List all test files
just test-stats                      # Show test statistics
just test-clean                      # Clean test artifacts
just test-help                       # Show all test commands
```

---

## Docker Commands

### Core Operations

```bash
just docker-up-all                   # Start entire ecosystem
just docker-up <profile>             # Start specific profile
just docker-down                     # Stop all services
just docker-down-clean               # Stop and remove volumes
just docker-restart-all              # Restart all services
just docker-restart <service>        # Restart specific service
```

### Profile-Specific

```bash
just docker-up-infrastructure        # postgres, redis, nats only
just docker-up-messaging             # infrastructure + message_engine
just docker-up-backend               # infrastructure + messaging + backend
just docker-up-frontend              # full web stack
just docker-up-analytics             # infrastructure + messaging + psychopomp
just docker-up-devtools              # mailcatcher, cypress
```

### Build Operations

```bash
just docker-build-all                # Build all images
just docker-build <service>          # Build specific service
just docker-build-clean <service>    # Build with no cache
just docker-pull                     # Pull latest images
```

### Logs and Monitoring

```bash
just docker-logs                     # View all logs (follow mode)
just docker-log <service>            # View specific service logs
just docker-log-tail <service> <n>   # Last N lines
just docker-ps                       # Show service status
just docker-status                   # Detailed status with health
```

### Shell Access

```bash
just docker-exec <service> <cmd>     # Execute command in service
just docker-shell-backend            # Bash in backend container
just docker-shell-frontend           # Shell in frontend container
just docker-shell-postgres           # Bash in postgres container
just docker-psql                     # Open psql in postgres
just docker-redis-cli                # Open redis-cli in redis
```

### Maintenance

```bash
just docker-config                   # Validate docker-compose config
just docker-version                  # Show Docker versions
just docker-prune                    # Clean dangling images/volumes
just docker-prune-all                # Clean everything
just docker-reset                    # Complete reset (stop, clean, rebuild)
just docker-disk-usage               # Show Docker disk usage
```

### Database Operations

```bash
just docker-db-backup [filename]     # Backup postgres database
just docker-db-restore <filename>    # Restore database from backup
just docker-db-migrate               # Run migrations in container
just docker-db-rollback              # Rollback migration in container
just docker-db-migration <name>      # Create new migration
```

### Health Checks

```bash
just docker-health                   # Check health of all services
just docker-wait-healthy <service> <timeout>  # Wait for service
```

### Development Helpers

```bash
just docker-logs-backend             # Follow backend logs
just docker-logs-frontend            # Follow frontend logs
just docker-logs-message-engine      # Follow message engine logs
just docker-logs-app                 # Follow all app logs
just docker-env <service>            # Show environment variables
just docker-inspect <service>        # Inspect service config
```

### Network Operations

```bash
just docker-networks                 # List all networks
just docker-network-inspect          # Inspect ASQ network
just docker-network-containers       # Show containers on network
```

### Volume Operations

```bash
just docker-volumes                  # List all volumes
just docker-volume-postgres          # Inspect postgres volume
just docker-volume-redis             # Inspect redis volume
just docker-volumes-backup           # Backup all volumes
```

### Help

```bash
just docker-help                     # Show Docker commands
just docker-quickstart               # Show quick start guide
```

---

## Service Commands

### Message Engine

```bash
# Docker Operations
just message-engine-build        # Build Docker image
just message-engine-clean        # Remove Docker image

# Development
just message-engine-run          # Run server locally (Python 3.9)
just message-engine-kill         # Kill Python processes

# Container Operations
just message-engine-start        # Start with docker-compose
just message-engine-stop         # Stop container
just message-engine-restart      # Restart container
just message-engine-logs         # View logs

# Code Quality
just message-engine-lint-fix     # Format with black

# Requirements
just message-engine-freeze       # Generate requirements.txt
just message-engine-freeze-dev   # Generate dev requirements
```

### Psychopomp

```bash
# Docker Operations
just psychopomp-build            # Build Docker image
just psychopomp-clean            # Remove Docker image

# Development
just psychopomp-run              # Run server locally (Python 3.8)
just psychopomp-kill             # Kill Python processes

# Container Operations
just psychopomp-start            # Start with docker-compose
just psychopomp-stop             # Stop container
just psychopomp-restart          # Restart container
just psychopomp-logs             # View logs
just psychopomp-start-logs       # Start and follow logs

# Code Quality
just psychopomp-lint-fix         # Format with black

# Requirements
just psychopomp-freeze           # Generate requirements.txt
just psychopomp-freeze-dev       # Generate dev requirements
```

---

## Locales Commands

Manage translation files with Phrase CLI.

### Phrase Translation Management

```bash
just locales-pull                # Pull translations from Phrase
just locales-push                # Push translations to Phrase
just locales-sync                # Push then pull (full sync)
just locales-tag-list            # List all Phrase tags
```

### Utilities

```bash
just locales-fix                 # Run corrector script to fix issues
```

**Requirements:**
- Phrase CLI must be installed: https://phrase.com/cli
- Phrase credentials must be configured

---

## Git Commands

Common git workflow utilities.

### Branch Operations

```bash
just git-push-current            # Push current branch to origin
just git-push-force              # Push with --force-with-lease
just git-branch                  # Show current branch name
```

### Commit Operations

```bash
just git-fixup COMMIT            # Create fixup commit and autosquash rebase
just git-undo-commit             # Undo last commit (keep changes staged)
just git-amend                   # Amend last commit without changing message
```

### Hooks

```bash
just git-hooks                   # Run pre-commit hooks on all files
just git-setup-hooks             # Install pre-commit hooks
```

### Status & Info

```bash
just git-status                  # Show git status
just git-log [NUM]               # Show recent commits (default: 10)
```

**Example Usage:**

```bash
# Fix up a previous commit
just git-fixup abc123

# Undo a commit but keep changes
just git-undo-commit

# Run all pre-commit checks
just git-hooks
```

---

## Orchestration Commands

High-level workflow commands for managing the entire development environment and multi-service operations.

### Setup Workflows

```bash
just dev-setup                   # Complete first-time development setup
                                 # (Python, pipenv, dbmate, configs, dependencies)

just setup-python-services       # Setup Python services only
                                 # (backend, message-engine, psychopomp)

just setup-quick                 # Quick setup (assumes Python already installed)
                                 # (dependencies only)
```

### Start/Stop Workflows

```bash
just start-all                   # Start entire stack (infrastructure + all services)
                                 # Ports: Frontend (3000), Backend (8000), Postgres (5432),
                                 # Redis (6379), Mailcatcher (1080), NATS (4222)

just start-dev                   # Start development environment (infrastructure + backend)

just stop-all                    # Stop all services

just restart-all                 # Restart all services
```

### Build Workflows

```bash
just build-all                   # Build all Docker images
                                 # (backend, message-engine, psychopomp)

just build SERVICE               # Build specific service
                                 # Example: just build backend
```

### Database Workflows

```bash
just db-full-setup               # Complete database setup (wait + setup + mock data)
just db-refresh                  # Reset database and reload test data
```

### Testing Workflows

```bash
just ci-full                     # Full CI simulation (lint + test all)
                                 # Steps: backend-lint, test-backend,
                                 #        frontend-lint, frontend-build
```

### Cleanup Workflows

```bash
just clean-all                   # Clean all build artifacts and caches
just clean-nuclear               # Nuclear option: stop everything, clean everything
                                 # (stop-all + docker-down-clean + clean-all)
```

### Logs

```bash
just logs-all                    # Follow logs from all application services
just logs-backend                # Follow logs from backend services
just logs-frontend               # Follow logs from frontend services
```

### Help

```bash
just orchestration-help          # Show all orchestration commands with descriptions
```

**Example Usage:**

```bash
# First-time setup and start
just dev-setup
just start-all
just db-full-setup
just test-quick

# Daily development workflow
just start-dev                   # Start infrastructure + backend
# Make code changes...
just test-backend
just stop-all

# Full CI check before pushing
just ci-full

# Clean slate restart
just clean-nuclear
just dev-setup
just start-all
```

---

## Workflows

### Daily Development

```bash
# Start working
just docker-up-backend               # Start backend services
just frontend-serve                  # Start frontend dev server
just test-watch-backend              # Watch backend tests

# Before committing
just test-quick                      # Run quick tests
just test-backend-coverage           # Check coverage
```

### Full Stack Development

```bash
# Start everything
just docker-up-all                   # Start all services
just docker-health                   # Verify health

# Setup database
just db-wait && just db-setup-pytest && just db-mock

# Run tests
just test-all                        # Run all tests
```

### Testing Workflow

```bash
# Unit tests during development
just test-backend-watch              # Auto-rerun on changes

# Before committing
just test-quick                      # Quick validation

# Full test suite
just test-all                        # Everything
```

### Database Workflow

```bash
# Fresh start
just db-reset                        # Drop and recreate
just db-mock                         # Add test data

# Create migration
just db-migrate "add_new_table"      # Create migration file
# Edit the migration file
just db-up                           # Apply migration

# Rollback if needed
just db-rollback                     # Undo last migration
```

### Docker Workflow

```bash
# Start development
just docker-up-infrastructure        # Start databases only
just db-wait && just db-setup-pytest # Setup database

# View logs
just docker-log backend              # Check backend logs

# Restart after changes
just docker-restart backend          # Restart backend only

# Clean slate
just docker-down-clean               # Stop and remove everything
just docker-up-all                   # Start fresh
```

---

## Environment Variables

Commands respect these environment variables:

### Database
- `DATABASE_URL` - PostgreSQL connection string (default: postgres://legion:password@127.0.0.1:5432/postgres)
- `PGPASSWORD` - PostgreSQL password (default: password)
- `DATABASE` - Database name (default: postgres)
- `SCHEMA` - PostgreSQL schema (default: asq)
- `PGUSER` - PostgreSQL user (default: legion)

### Pipenv
- `PIPENV_PIPFILE` - Path to Pipfile (auto-set by backend.just)
- `PIPENV_VENV_IN_PROJECT` - Create venv in project (default: 1)
- `PIPENV_IGNORE_VIRTUALENVS` - Ignore system virtualenvs (default: 1)

---

## Tips & Tricks

### Running Multiple Commands

```bash
# Sequential (use &&)
just db-wait && just db-setup && just test-backend

# Parallel (not supported directly, use shell backgrounds)
just docker-logs-backend &
just docker-logs-frontend &
```

### Passing Arguments

```bash
# Commands with arguments
just db-migrate "add_user_table"
just test-backend-file backend/tests/test_venue.py
just test-backend-spec "backend/tests/test_venue.py::TestDeletedVenue"
just docker-log-tail backend 100
```

### Using Aliases

The root justfile defines these aliases:
```bash
just test                            # Alias for backend-test
```

### Getting Help

```bash
just --list                          # Show all commands
just --show <command>                # Show command definition
just db-help                         # Database command help
just test-help                       # Testing command help
just docker-help                     # Docker command help
```

### Shell Completion

Add to your shell rc file:
```bash
# Bash
eval "$(just --completions bash)"

# Zsh
eval "$(just --completions zsh)"

# Fish
just --completions fish | source
```

---

## Module Organization

Commands are organized into these modules:

- `scripts/just/backend.just` - Backend development commands (46 commands)
- `scripts/just/frontend.just` - Frontend development commands (9 commands)
- `scripts/just/docker.just` - Docker operations (50+ commands)
- `scripts/just/database.just` - Database operations (22 commands)
- `scripts/just/testing.just` - Testing commands (45+ commands)
- `scripts/just/message-engine.just` - Message engine service (11 commands)
- `scripts/just/psychopomp.just` - Psychopomp service (12 commands)
- `scripts/just/locales.just` - Translation management (5 commands)
- `scripts/just/git.just` - Git utilities (12 commands)
- `scripts/just/orchestration.just` - Multi-service workflows (18 commands)

**Total: 235+ commands across 10 modules**

All modules are imported in the root `justfile`.

---

## Common Issues

### Database Connection Errors

```bash
# Ensure Docker services are running
just docker-up-infrastructure
just docker-health

# Wait for database
just db-wait
```

### Pipenv Not Found

```bash
# Install local pipenv
just backend-install-pipenv
```

### Port Already in Use

```bash
# Check what's running
just docker-ps

# Stop all services
just docker-down

# Or kill specific port
lsof -ti:8000 | xargs kill -9
```

### Test Database Issues

```bash
# Reset test database
just db-reset
just db-setup-pytest
just db-mock
```

---

## Migration from Make

If you're migrating from Makefiles, here's a quick reference:

| Old (Make) | New (Just) |
|------------|------------|
| `make test` | `just test-backend` |
| `make db_up` | `just db-up` |
| `make db_mock` | `just db-mock` |
| `make build` | `just docker-build backend` |
| `make start` | `just docker-up-backend` |
| `make logs` | `just docker-log backend` |

See the full migration guide in `local/agents/makefile-to-just-epic/`.

---

## Contributing

When adding new commands:

1. **Choose the right module** - Add commands to the appropriate `.just` file
2. **Follow naming conventions** - Use `service-action-target` pattern
3. **Add descriptions** - Use `#` comments above commands
4. **Test thoroughly** - Ensure commands work from repository root
5. **Update this documentation** - Add new commands to relevant sections

---

## Version History

- **v1.3** (2025-11-01) - Phase 5-6: Orchestration and migration completion
  - Added orchestration module (18 commands)
  - Removed all legacy Makefiles (83 commands migrated)
  - Updated CLAUDE.md and README.md with comprehensive Just documentation
  - Total: 235+ commands across 10 modules
  - **Migration Status: COMPLETE** ✅

- **v1.2** (2025-11-01) - Phase 4: Supporting modules
  - Added locales module (5 commands)
  - Added git utilities module (12 commands)
  - Total: 217 commands

- **v1.1** (2025-11-01) - Phase 3: Service modules
  - Added message-engine module (11 commands)
  - Added psychopomp module (12 commands)
  - Consolidated service directories
  - Total: 200 commands

- **v1.0** (2025-11-01) - Phases 1-2: Core modules
  - Database module (22 commands)
  - Testing module (45+ commands)
  - Backend module (46 commands)
  - Frontend module (9 commands)
  - Docker module (50+ commands)
  - Total: 172+ commands

---

**Last Updated:** 2025-11-01
**Maintained By:** ASQ Global Development Team
**Repository:** asq-global monorepo
