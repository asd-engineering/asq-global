# Psychopomp Module
# Commands for the psychopomp service (analytics & webhooks)

_pp_root := justfile_directory()
_pp_service_dir := _pp_root + "/services/psychopomp"
_pp_app_dir := _pp_service_dir + "/app"
_pp_docker_dir := _pp_root + "/docker"

# Docker image configuration
_pp_image_name := "asq-psychopomp"
_pp_image_tag := "local"
_pp_container_name := "psychopomp"

# ============================================================================
# DOCKER OPERATIONS
# ============================================================================

# Build psychopomp Docker image
psychopomp-build:
    cd "{{_pp_service_dir}}" && docker build . --tag {{_pp_image_name}}:{{_pp_image_tag}}

# Remove psychopomp Docker image
psychopomp-clean:
    docker rmi {{_pp_image_name}}:{{_pp_image_tag}}

# ============================================================================
# DEVELOPMENT
# ============================================================================

# Run psychopomp server locally (requires Python 3.8)
psychopomp-run:
    cd "{{_pp_app_dir}}" && python server.py

# Kill all Python processes for psychopomp
psychopomp-kill:
    pkill -9 python || true

# ============================================================================
# CONTAINER OPERATIONS
# ============================================================================

# Start psychopomp container with docker-compose
psychopomp-start:
    cd "{{_pp_docker_dir}}" && docker compose up -d {{_pp_container_name}}

# Stop psychopomp container
psychopomp-stop:
    docker container kill {{_pp_container_name}} || true
    docker rm {{_pp_container_name}} || true

# View psychopomp logs
psychopomp-logs:
    docker logs {{_pp_container_name}} --follow --tail 1000

# Restart psychopomp container
psychopomp-restart: psychopomp-stop psychopomp-start

# Start with docker-compose and follow logs
psychopomp-start-logs: psychopomp-start
    docker logs {{_pp_container_name}} --follow --tail 1000

# ============================================================================
# CODE QUALITY
# ============================================================================

# Format code with black (skip string normalization)
psychopomp-lint-fix:
    cd "{{_pp_service_dir}}" && pipenv run black --skip-string-normalization app

# ============================================================================
# REQUIREMENTS MANAGEMENT
# ============================================================================

# Generate requirements.txt from Pipfile.lock
psychopomp-freeze:
    cd "{{_pp_service_dir}}" && pipenv requirements > requirements.txt
    @echo "✅ requirements.txt updated"

# Generate requirements-dev.txt from Pipfile.lock
psychopomp-freeze-dev:
    cd "{{_pp_service_dir}}" && pipenv requirements --dev-only > requirements-dev.txt
    @echo "✅ requirements-dev.txt updated"

# ============================================================================
# HELP
# ============================================================================

# Show psychopomp commands
psychopomp-help:
    @echo "🔮 Psychopomp Commands"
    @echo "======================"
    @echo ""
    @echo "Docker Operations:"
    @echo "  just psychopomp-build          # Build Docker image"
    @echo "  just psychopomp-clean          # Remove Docker image"
    @echo ""
    @echo "Development:"
    @echo "  just psychopomp-run            # Run server locally"
    @echo "  just psychopomp-kill           # Kill Python processes"
    @echo ""
    @echo "Container Operations:"
    @echo "  just psychopomp-start          # Start container"
    @echo "  just psychopomp-stop           # Stop container"
    @echo "  just psychopomp-restart        # Restart container"
    @echo "  just psychopomp-logs           # View logs"
    @echo "  just psychopomp-start-logs     # Start and follow logs"
    @echo ""
    @echo "Code Quality:"
    @echo "  just psychopomp-lint-fix       # Format with black"
    @echo ""
    @echo "Requirements:"
    @echo "  just psychopomp-freeze         # Generate requirements.txt"
    @echo "  just psychopomp-freeze-dev     # Generate dev requirements"
