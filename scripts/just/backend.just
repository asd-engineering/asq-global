root := justfile_directory()
local_dir := root + "/local"
local_bin := local_dir + "/bin"
python_prefix := local_dir + "/python-3.11.6"
python_exe := python_prefix + "/bin/python3.11"
pipenv_exe := python_prefix + "/bin/pipenv"
dbmate_exe := local_bin + "/dbmate"
pipfile_path := root + "/apps/backend/Pipfile"
pipenv_env_dir := root + "/apps/backend/.venv"

# set export PATH := "{{local_bin}}:{{env.PATH}}"
export PIPENV_PIPFILE := pipfile_path
export PIPENV_VENV_IN_PROJECT := "1"
export PIPENV_IGNORE_VIRTUALENVS := "1"
export PIPENV_YES := "1"

# Install CPython 3.11 into ./local (requires sudo for apt packages).
backend-install-python:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -x "{{python_exe}}" ]; then
        echo "Python 3.11.6 already installed at {{python_exe}}"
        "{{python_exe}}" --version
    else
        mkdir -p "{{local_bin}}"
        bash apps/backend/scripts/install_py3116.sh
    fi

# Upgrade pip and optionally install additional packages to the local Python.
backend-python-install-package *packages:
    "{{python_exe}}" -m pip install --upgrade {{packages}}

# Ensure Pipenv is installed alongside the local Python toolchain.
backend-install-pipenv:
    "{{python_exe}}" -m pip install --upgrade pipenv

# Install dbmate CLI into ./local/bin without sudo.
backend-install-dbmate:
    mkdir -p "{{local_bin}}"
    curl -fsSL -o "{{dbmate_exe}}" https://github.com/amacneil/dbmate/releases/download/v1.11.0/dbmate-linux-amd64
    chmod +x "{{dbmate_exe}}"

# Copy local config stub if missing.
backend-setup-config:
    test -d apps/backend/config/local || cp -R apps/backend/config/local.example apps/backend/config/local

# Prepare docker data directories (uses sudo inside make.sh).
backend-init-local-docker:
    cd apps/backend && ./make.sh init_local_docker

# Install backend dependencies with Pipenv (project-local venv).
backend-pipenv-install:
    cd apps/backend && "{{pipenv_exe}}" install --dev --skip-lock --python "{{python_exe}}"

# Ensure the Pipenv environment exists.
# backend-ensure-env:
#     if [ ! -f "{{pipenv_env_dir}}/pyvenv.cfg" ]; then
#         just backend-pipenv-install
#     fi

# Execute backend pytest suite via Pipenv (expects backend-pipenv-install).
backend-test:
    # just backend-ensure-env
    cd apps/backend && "{{pipenv_exe}}" run python -m pytest

# Shim recipes for repo-local binaries.
python *args:
    "{{python_exe}}" {{args}}

pipenv *args:
    "{{pipenv_exe}}" {{args}}

dbmate *args:
    "{{dbmate_exe}}" {{args}}

# ============================================================================
# DOCKER OPERATIONS
# ============================================================================

# Build backend Docker image
backend-docker-build:
    cd apps/backend && docker-compose build

# Start backend container
backend-docker-start:
    #!/usr/bin/env bash
    set -euo pipefail
    if docker container inspect backend > /dev/null 2>&1; then
        docker-compose start backend
    else
        docker-compose up -d backend
    fi
    docker logs backend --follow --tail 1000

# Stop backend container
backend-docker-stop:
    docker container kill backend
    docker rm backend

# Connect to backend container
backend-docker-connect:
    docker exec -it backend /bin/bash

# View backend container logs
backend-docker-logs:
    docker logs backend --follow --tail 1000

# Rebuild backend container
backend-docker-rebuild:
    docker stop backend
    docker rm backend
    just backend-docker-build
    docker-compose up -d backend

# Clean backend Docker images
backend-docker-clean:
    docker rmi asq:backend

# Prune Docker images
backend-docker-prune:
    docker image prune

# ============================================================================
# REQUIREMENTS MANAGEMENT
# ============================================================================

# Generate requirements.txt from Pipfile.lock
backend-freeze:
    cd apps/backend && "{{pipenv_exe}}" requirements > requirements.txt
    @echo "✅ requirements.txt updated"

# Generate requirements-dev.txt from Pipfile.lock
backend-freeze-dev:
    cd apps/backend && "{{pipenv_exe}}" requirements --dev > requirements-dev.txt
    @echo "✅ requirements-dev.txt updated"

# ============================================================================
# LINTING & CODE QUALITY
# ============================================================================

# Run linting (flake8 + autopep8 + jscpd)
backend-lint:
    @echo "Running Flake8..."
    cd apps/backend && "{{pipenv_exe}}" run flake8 backend
    @echo "Running autopep8..."
    cd apps/backend && "{{pipenv_exe}}" run autopep8 -r --aggressive --diff backend
    @echo "Identifying copy and paste behaviour..."
    jscpd --min-lines 10 --format 'python' apps/backend/backend/

# Fix linting issues with black
backend-lint-fix:
    cd apps/backend && "{{pipenv_exe}}" run black --skip-string-normalization backend
    @echo "✅ Code formatted with black"

# Run type checking with mypy
backend-lint-typing:
    cd apps/backend && "{{pipenv_exe}}" run mypy

# Detect code duplication
backend-lint-clone:
    jscpd --min-lines 10 --format 'python, plsql, sql' apps/backend/backend/

# Show flake8 plugins
backend-lint-plugins:
    cd apps/backend && "{{pipenv_exe}}" run flake8 --version

# Validate CircleCI config
backend-lint-ci-config:
    circleci config validate

# ============================================================================
# UTILITIES
# ============================================================================

# Kill all Python processes
backend-kill:
    pkill -9 python || true

# Clean Python cache files
backend-clean-pyc:
    find apps/backend -name '*.pyc' -exec rm --force {} +
    find apps/backend -name '*.pyo' -exec rm --force {} +
    find apps/backend -name '*~' -exec rm --force {} +
    @echo "✅ Python cache files cleaned"

# View Postgres logs
backend-logs-postgres:
    docker logs postgres_local --tail=300

# View Message Engine logs
backend-logs-engine:
    docker logs message_engine --tail=300

# View NATS logs
backend-logs-nats:
    docker logs nats_local --tail=300

# View Psychopomp logs
backend-logs-psychopomp:
    docker logs psychopomp --tail=300

# ============================================================================
# POWA (POSTGRESQL WORKLOAD ANALYZER)
# ============================================================================

# Prepare PoWA dependencies
backend-powa-prepare:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "Installing PoWA dependencies..."
    sudo apt install libpq-dev
    pip3 install --user --no-cache-dir psycopg2-binary==2.8.5
    pip3 install --user --no-cache-dir git+https://github.com/powa-team/powa-web.git@77acea0098b42100a2bf7bb3c383f1cc49b59fef#egg=powa-web
    echo "✅ PoWA dependencies installed"

# Setup PoWA monitoring
backend-powa-setup: backend-powa-prepare
    cd apps/backend && "{{pipenv_exe}}" run PGPASSWORD=password psql postgres://legion:password@127.0.0.1:5432/postgres -f backend/db/scripts/db/sql/psql_powa.sql
    @echo "✅ PoWA setup complete"

# Start PoWA web interface
backend-powa-web: backend-powa-setup
    cd apps/backend && "{{pipenv_exe}}" run powa-web --address=127.0.0.1 --config=config/powa/db.conf

# ============================================================================
# DOCKER COMPOSE OPERATIONS
# ============================================================================

# Start services with docker-compose
backend-compose-up:
    cd apps/backend && docker-compose up -d

# Stop services with docker-compose
backend-compose-down:
    cd apps/backend && docker-compose down

# Delete postgres data and stop
backend-compose-del: backend-compose-down
    sudo rm -rf /tmp/data/postgres

# View postgres logs
backend-compose-postgres:
    docker logs postgres_local

# ============================================================================
# DEVELOPMENT
# ============================================================================

# Setup development environment
backend-setup-env:
    sudo -H pip install pre-commit
    pre-commit install && pre-commit install -t pre-push
    just backend-pipenv-install
    @echo "✅ Development environment setup complete"

# Run pre-commit hooks
backend-hooks:
    cd apps/backend && pre-commit run --all-files

# Refresh GraphQL schema
backend-refresh-schema:
    cd apps/backend && "{{pipenv_exe}}" run python scripts/stitch_schema.py
    @echo "✅ GraphQL schema refreshed"

# Fix postgres config permissions
backend-postgres-fix-conf:
    sudo chown ${USER}:${USER} deploy/postgres/postgresql.conf

# Start backend with compose (pull + start)
backend-start:
    cd apps/backend && docker-compose pull || true
    just backend-docker-start

# Stop backend
backend-stop: backend-docker-stop

# Connect to backend (alias for docker-connect)
backend-connect: backend-docker-connect
