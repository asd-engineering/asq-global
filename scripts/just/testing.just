# Testing Module
# Unified testing commands for all services and test types

_test_root := justfile_directory()
_local_dir := _test_root + "/local"
_python_prefix := _local_dir + "/python-3.11.6"
_pipenv_exe := _python_prefix + "/bin/pipenv"
backend_dir := _test_root + "/apps/backend"
frontend_dir := _test_root + "/apps/frontend"
cypress_dir := _test_root + "/qa/cypress"
k6_dir := _test_root + "/qa/k6"

# Note: PIPENV_* environment variables are exported by backend.just

# ============================================================================
# BACKEND TESTS
# ============================================================================

# Run backend pytest tests (delegates to backend-test from backend.just)
test-backend *args:
    just backend-test {{args}}

# Run backend tests with coverage report
test-backend-coverage:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{backend_dir}}"
    PIPENV_PIPFILE="{{backend_dir}}/Pipfile" PIPENV_VENV_IN_PROJECT=1 PIPENV_IGNORE_VIRTUALENVS=1 "{{_pipenv_exe}}" run pytest --cov=backend backend/tests --cov-report html
    echo "✅ Coverage report generated in apps/backend/htmlcov/index.html"

# Run backend tests in verbose mode
test-backend-verbose:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{backend_dir}}"
    PIPENV_PIPFILE="{{backend_dir}}/Pipfile" PIPENV_VENV_IN_PROJECT=1 PIPENV_IGNORE_VIRTUALENVS=1 "{{_pipenv_exe}}" run pytest -v

# Run backend tests with pdb debugger on failure
test-backend-debug:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{backend_dir}}"
    PIPENV_PIPFILE="{{backend_dir}}/Pipfile" PIPENV_VENV_IN_PROJECT=1 PIPENV_IGNORE_VIRTUALENVS=1 "{{_pipenv_exe}}" run pytest -v --pdb

# Run specific backend test file
test-backend-file file:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{backend_dir}}"
    PIPENV_PIPFILE="{{backend_dir}}/Pipfile" PIPENV_VENV_IN_PROJECT=1 PIPENV_IGNORE_VIRTUALENVS=1 "{{_pipenv_exe}}" run pytest "{{file}}"

# Run specific backend test class or function
test-backend-spec spec:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{backend_dir}}"
    PIPENV_PIPFILE="{{backend_dir}}/Pipfile" PIPENV_VENV_IN_PROJECT=1 PIPENV_IGNORE_VIRTUALENVS=1 "{{_pipenv_exe}}" run pytest "{{spec}}"

# Run backend test sequentially N times (for flaky test detection)
test-backend-sequential count test_path:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "Running test {{count}} times: {{test_path}}"
    for i in $(seq 1 {{count}}); do
        echo "=== Run $i/{{count}} ==="
        cd "{{backend_dir}}"
        PIPENV_PIPFILE="{{backend_dir}}/Pipfile" PIPENV_VENV_IN_PROJECT=1 PIPENV_IGNORE_VIRTUALENVS=1 "{{_pipenv_exe}}" run pytest "{{test_path}}"
    done
    echo "✅ All {{count}} runs completed successfully"

# Run backend tests and watch for changes
test-backend-watch:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{backend_dir}}"
    PIPENV_PIPFILE="{{backend_dir}}/Pipfile" PIPENV_VENV_IN_PROJECT=1 PIPENV_IGNORE_VIRTUALENVS=1 "{{_pipenv_exe}}" run pytest-watch

# ============================================================================
# FRONTEND TESTS
# ============================================================================

# Run frontend unit tests (if configured)
test-frontend:
    #!/usr/bin/env bash
    set -euo pipefail
    if grep -q '"test"' "{{frontend_dir}}/package.json"; then
        cd "{{frontend_dir}}" && npm run test
    else
        echo "⚠️  Frontend unit tests not configured in package.json"
        echo "Skipping frontend unit tests"
    fi

# Run frontend tests in watch mode
test-frontend-watch:
    #!/usr/bin/env bash
    set -euo pipefail
    if grep -q '"test:watch"' "{{frontend_dir}}/package.json"; then
        cd "{{frontend_dir}}" && npm run test:watch
    else
        echo "⚠️  Frontend watch mode not configured"
    fi

# ============================================================================
# E2E TESTS (CYPRESS)
# ============================================================================

# Run all Cypress E2E tests
test-e2e:
    cd "{{cypress_dir}}" && npm run test:ci:frontend

# Run Cypress E2E tests in headed mode (with browser UI)
test-e2e-headed:
    cd "{{cypress_dir}}" && npm run cy:open

# Run Cypress backend API tests
test-e2e-backend:
    cd "{{cypress_dir}}" && BASE_URL=http://localhost:8000 npm run test:ci:backend

# Run Cypress frontend tests
test-e2e-frontend:
    cd "{{cypress_dir}}" && npm run test:ci:frontend

# Run Cypress tests in Chrome browser
test-e2e-chrome:
    cd "{{cypress_dir}}" && cypress run --browser chrome

# Run Cypress tests in Firefox browser
test-e2e-firefox:
    cd "{{cypress_dir}}" && cypress run --browser firefox

# Run Cypress tests in Electron (headless)
test-e2e-electron:
    cd "{{cypress_dir}}" && cypress run --browser electron

# Run specific Cypress spec file
test-e2e-spec spec:
    cd "{{cypress_dir}}" && cypress run --spec "{{spec}}"

# Open Cypress interactive test runner
test-e2e-open:
    cd "{{cypress_dir}}" && npm run cy:open

# ============================================================================
# PERFORMANCE TESTS (K6)
# ============================================================================

# Run k6 performance tests
test-k6:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v k6 >/dev/null 2>&1; then
        cd "{{k6_dir}}" && k6 run src/tests/backend/graphql/simple.js
    else
        echo "❌ k6 not installed. Install with: sudo snap install k6"
        exit 1
    fi

# Run k6 stress test
test-k6-stress:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v k6 >/dev/null 2>&1; then
        cd "{{k6_dir}}" && k6 run --vus 100 --duration 30s src/tests/backend/graphql/simple.js
    else
        echo "❌ k6 not installed. Install with: sudo snap install k6"
        exit 1
    fi

# Run k6 REST API tests
test-k6-rest:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v k6 >/dev/null 2>&1; then
        cd "{{k6_dir}}" && k6 run src/tests/backend/rest/simple.js
    else
        echo "❌ k6 not installed"
        exit 1
    fi

# Run k6 GraphQL tests
test-k6-graphql:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v k6 >/dev/null 2>&1; then
        cd "{{k6_dir}}" && k6 run src/tests/backend/graphql/simple.js
    else
        echo "❌ k6 not installed"
        exit 1
    fi

# Run k6 with custom VUs and duration
test-k6-custom vus duration:
    #!/usr/bin/env bash
    set -euo pipefail
    if command -v k6 >/dev/null 2>&1; then
        cd "{{k6_dir}}" && k6 run --vus {{vus}} --duration {{duration}} src/tests/backend/graphql/simple.js
    else
        echo "❌ k6 not installed"
        exit 1
    fi

# ============================================================================
# TEST ORCHESTRATION
# ============================================================================

# Run all unit tests (backend + frontend)
test-unit:
    @echo "🧪 Running all unit tests..."
    just test-backend
    just test-frontend
    @echo "✅ All unit tests completed"

# Run quick tests (unit tests only, no E2E)
test-quick:
    @echo "⚡ Running quick tests (unit only)..."
    just test-backend
    just test-frontend
    @echo "✅ Quick tests completed"

# Run all tests (unit + E2E)
test-all:
    @echo "🧪 Running all tests (unit + E2E)..."
    just test-backend
    just test-frontend
    just test-e2e
    @echo "✅ All tests completed successfully"

# Run full test suite (unit + E2E + performance)
test-full:
    @echo "🧪 Running full test suite..."
    just test-backend
    just test-frontend
    just test-e2e
    just test-k6
    @echo "✅ Full test suite completed"

# Run CI test simulation
test-ci:
    @echo "🔧 Running CI test simulation..."
    @echo "1. Backend tests..."
    just test-backend
    @echo "2. Frontend tests..."
    just test-frontend
    @echo "3. E2E tests..."
    just test-e2e-backend
    just test-e2e-frontend
    @echo "✅ CI test simulation completed"

# Run tests with coverage for all services
test-coverage:
    @echo "📊 Running tests with coverage..."
    just test-backend-coverage
    @echo "✅ Coverage reports generated"

# ============================================================================
# TEST ENVIRONMENT MANAGEMENT
# ============================================================================

# Setup test database
test-db-setup:
    @echo "🗄️  Setting up test database..."
    just db-setup-pytest
    @echo "✅ Test database ready"

# Reset test database
test-db-reset:
    @echo "🔄 Resetting test database..."
    just db-reset
    just db-setup-pytest
    @echo "✅ Test database reset"

# Run tests with fresh database
test-with-fresh-db:
    @echo "🧪 Running tests with fresh database..."
    just test-db-reset
    just test-backend
    @echo "✅ Tests completed with fresh database"

# ============================================================================
# WATCH MODES
# ============================================================================

# Watch backend tests (auto-rerun on changes)
test-watch-backend:
    cd "{{backend_dir}}" && pipenv run pytest-watch

# Watch frontend tests (auto-rerun on changes)
test-watch-frontend:
    just test-frontend-watch

# Watch all tests
test-watch:
    @echo "👀 Watching tests (backend only, use separate terminals for frontend)"
    just test-watch-backend

# ============================================================================
# UTILITIES
# ============================================================================

# List all test files
test-list:
    @echo "Backend tests:"
    @find "{{backend_dir}}/backend/tests" -name "test_*.py" -o -name "*_test.py" | sort
    @echo ""
    @echo "Cypress E2E tests:"
    @find "{{cypress_dir}}/cypress/e2e" -name "*.spec.cy.ts" | sort
    @echo ""
    @echo "K6 performance tests:"
    @find "{{k6_dir}}/src/tests" -name "*.js" | sort

# Show test statistics
test-stats:
    @echo "📊 Test Statistics"
    @echo "=================="
    @echo ""
    @echo "Backend tests:"
    @find "{{backend_dir}}/backend/tests" -name "test_*.py" -o -name "*_test.py" | wc -l | xargs echo "  Files:"
    @echo ""
    @echo "Cypress E2E tests:"
    @find "{{cypress_dir}}/cypress/e2e" -name "*.spec.cy.ts" | wc -l | xargs echo "  Files:"
    @echo ""
    @echo "K6 performance tests:"
    @find "{{k6_dir}}/src/tests" -name "*.js" | wc -l | xargs echo "  Files:"

# Clean test artifacts
test-clean:
    @echo "🧹 Cleaning test artifacts..."
    rm -rf "{{backend_dir}}/htmlcov"
    rm -rf "{{backend_dir}}/.coverage"
    rm -rf "{{backend_dir}}/.pytest_cache"
    rm -rf "{{cypress_dir}}/cypress/screenshots"
    rm -rf "{{cypress_dir}}/cypress/videos"
    find "{{_test_root}}" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find "{{_test_root}}" -type f -name "*.pyc" -delete 2>/dev/null || true
    @echo "✅ Test artifacts cleaned"

# Show test help
test-help:
    @echo "🧪 Testing Commands"
    @echo "==================="
    @echo ""
    @echo "Backend Tests:"
    @echo "  just test-backend              # Run pytest"
    @echo "  just test-backend-coverage     # With coverage report"
    @echo "  just test-backend-debug        # With pdb debugger"
    @echo "  just test-backend-file FILE    # Run specific file"
    @echo ""
    @echo "Frontend Tests:"
    @echo "  just test-frontend             # Run unit tests"
    @echo "  just test-frontend-watch       # Watch mode"
    @echo ""
    @echo "E2E Tests:"
    @echo "  just test-e2e                  # Run all E2E tests"
    @echo "  just test-e2e-headed           # With browser UI"
    @echo "  just test-e2e-backend          # Backend API tests"
    @echo "  just test-e2e-frontend         # Frontend tests"
    @echo "  just test-e2e-open             # Interactive runner"
    @echo ""
    @echo "Performance Tests:"
    @echo "  just test-k6                   # Run k6 tests"
    @echo "  just test-k6-stress            # Stress test"
    @echo ""
    @echo "Orchestration:"
    @echo "  just test-all                  # All tests"
    @echo "  just test-quick                # Unit tests only"
    @echo "  just test-ci                   # CI simulation"
    @echo "  just test-unit                 # All unit tests"
    @echo ""
    @echo "Utilities:"
    @echo "  just test-list                 # List all test files"
    @echo "  just test-stats                # Show statistics"
    @echo "  just test-clean                # Clean artifacts"
