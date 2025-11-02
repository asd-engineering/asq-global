set shell := ["bash", "-euxo", "pipefail", "-c"]

import "./scripts/just/backend.just"
import "./scripts/just/frontend.just"
import "./scripts/just/docker.just"
import "./scripts/just/database.just"
import "./scripts/just/testing.just"
import "./scripts/just/message-engine.just"
import "./scripts/just/psychopomp.just"
import "./scripts/just/locales.just"
import "./scripts/just/git.just"
import "./scripts/just/orchestration.just"

# Load environment variables from root .env (working file for orchestration)
# Note: Root .env is generated from local/.env via 'just env-setup'
set dotenv-load

# Default target shows available recipes.
default:
    @just --list
    @echo ""
    @echo "Quick start:"
    @echo "  just dev-setup     # First-time development setup"
    @echo "  just start-all     # Start all services"
    @echo "  just test-quick    # Run quick tests"

alias test := backend-test
