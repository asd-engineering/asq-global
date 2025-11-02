# Message Engine Module
# Commands for the message engine service (email/SMS handling)

_me_root := justfile_directory()
_me_service_dir := _me_root + "/services/message-engine"
_me_srv_dir := _me_service_dir + "/srv"
_me_docker_dir := _me_root + "/docker"

# Docker image configuration
_me_image_name := "asq-message-engine"
_me_image_tag := "local"
_me_container_name := "message_engine"

# ============================================================================
# DOCKER OPERATIONS
# ============================================================================

# Build message engine Docker image
message-engine-build:
    cd "{{_me_service_dir}}" && docker build . --tag {{_me_image_name}}:{{_me_image_tag}}

# Remove message engine Docker image
message-engine-clean:
    docker rmi {{_me_image_name}}:{{_me_image_tag}}

# ============================================================================
# DEVELOPMENT
# ============================================================================

# Run message engine server locally (requires Python 3.9)
message-engine-run:
    cd "{{_me_srv_dir}}" && python server.py

# Kill all Python processes for message engine
message-engine-kill:
    pkill -9 python || true

# ============================================================================
# CONTAINER OPERATIONS
# ============================================================================

# Start message engine container with docker-compose
message-engine-start:
    cd "{{_me_docker_dir}}" && docker compose up -d {{_me_container_name}}

# Stop message engine container
message-engine-stop:
    docker container kill {{_me_container_name}} || true
    docker rm {{_me_container_name}} || true

# View message engine logs
message-engine-logs:
    docker logs {{_me_container_name}} --follow --tail 1000

# Restart message engine container
message-engine-restart: message-engine-stop message-engine-start

# ============================================================================
# CODE QUALITY
# ============================================================================

# Format code with black (skip string normalization)
message-engine-lint-fix:
    cd "{{_me_srv_dir}}" && pipenv run black --skip-string-normalization ./

# ============================================================================
# REQUIREMENTS MANAGEMENT
# ============================================================================

# Generate requirements.txt from Pipfile.lock
message-engine-freeze:
    cd "{{_me_service_dir}}" && pipenv requirements > srv/requirements.txt
    @echo "✅ srv/requirements.txt updated"

# Generate requirements-dev.txt from Pipfile.lock
message-engine-freeze-dev:
    cd "{{_me_service_dir}}" && pipenv requirements --dev-only > srv/requirements-dev.txt
    @echo "✅ srv/requirements-dev.txt updated"

# ============================================================================
# HELP
# ============================================================================

# Show message engine commands
message-engine-help:
    @echo "📨 Message Engine Commands"
    @echo "========================="
    @echo ""
    @echo "Docker Operations:"
    @echo "  just message-engine-build      # Build Docker image"
    @echo "  just message-engine-clean      # Remove Docker image"
    @echo ""
    @echo "Development:"
    @echo "  just message-engine-run        # Run server locally"
    @echo "  just message-engine-kill       # Kill Python processes"
    @echo ""
    @echo "Container Operations:"
    @echo "  just message-engine-start      # Start container"
    @echo "  just message-engine-stop       # Stop container"
    @echo "  just message-engine-restart    # Restart container"
    @echo "  just message-engine-logs       # View logs"
    @echo ""
    @echo "Code Quality:"
    @echo "  just message-engine-lint-fix   # Format with black"
    @echo ""
    @echo "Requirements:"
    @echo "  just message-engine-freeze     # Generate requirements.txt"
    @echo "  just message-engine-freeze-dev # Generate dev requirements"
