# ASQ Global Docker Infrastructure

This directory contains the unified Docker Compose configuration for the entire ASQ Global ecosystem.

## Quick Start

```bash
# From repository root, use just commands:
just docker-up-all              # Start entire ecosystem
just docker-down                # Stop all services
just docker-logs                # View all logs
```

## Architecture Overview

### Service Profiles

The Docker Compose configuration uses profiles to organize services into logical groups:

| Profile          | Description                                    | Services                        |
|------------------|------------------------------------------------|---------------------------------|
| `infrastructure` | Core infrastructure services                   | postgres, redis, nats           |
| `messaging`      | Message processing                             | message_engine                  |
| `backend`        | Backend API (includes infrastructure)          | backend + dependencies          |
| `frontend`       | Full web application stack                     | frontend + backend + deps       |
| `analytics`      | Analytics and webhooks                         | psychopomp + dependencies       |
| `devtools`       | Development utilities                          | mailcatcher, cypress            |
| `all`            | Complete ecosystem                             | All services                    |

### Port Mapping

| Service         | Port(s)           | Purpose                    |
|-----------------|-------------------|----------------------------|
| postgres        | 5432              | PostgreSQL database        |
| redis           | 6379              | Redis cache                |
| nats            | 4222              | NATS messaging             |
| backend         | 8000              | GraphQL API                |
| frontend        | 3000              | Web application            |
| psychopomp      | 8080              | Analytics webhooks         |
| mailcatcher     | 1080, 1025        | Email testing UI & SMTP    |

All ports are bound to `127.0.0.1` (localhost only) for security.

## Usage

### Starting Services

```bash
# Start specific profile
just docker-up infrastructure    # Only postgres, redis, nats
just docker-up backend           # Backend + dependencies
just docker-up frontend          # Full frontend stack
just docker-up analytics         # Analytics services
just docker-up devtools          # Development tools
just docker-up-all               # Everything

# Start with docker compose directly
cd docker
docker compose --profile backend up -d
```

### Stopping Services

```bash
# Stop all services
just docker-down

# Stop and remove volumes (clean slate)
just docker-down-clean

# Stop with docker compose directly
cd docker
docker compose --profile all down
```

### Viewing Logs

```bash
# All services
just docker-logs

# Specific service
just docker-log backend
just docker-log postgres

# With docker compose directly
cd docker
docker compose logs -f backend
```

### Building Images

```bash
# Build all images
just docker-build-all

# Build specific service
just docker-build backend

# With docker compose directly
cd docker
docker compose build backend
```

### Maintenance

```bash
# View running services
just docker-ps

# Restart specific service
just docker-restart backend

# Execute command in service
just docker-exec backend bash

# Pull latest images
just docker-pull

# Clean up dangling images/volumes
just docker-prune

# Complete reset (stop, clean, rebuild, start)
just docker-reset
```

## Configuration

### Environment Variables

1. Copy the example environment file:
   ```bash
   cp docker/.env.example docker/.env
   ```

2. Edit `docker/.env` with your local configuration

3. Key variables to review:
   - Database credentials (POSTGRES_*)
   - API keys (POSTMARK_*, SPRYNGSMS_*, etc.)
   - Feature flags (TEST_MODE, DEBUG, etc.)
   - External service URLs

### Local Development Overrides

For local development with hot-reload:

1. Use `docker-compose.override.yml` (already configured)
2. Create `docker-compose.override.local.yml` for personal overrides (gitignored)

Example personal override:
```yaml
# docker/docker-compose.override.local.yml
version: '3.8'

services:
  backend:
    environment:
      DEBUG: 'True'
      LOG_LEVEL: DEBUG
```

## Service Dependencies

```
Infrastructure Layer
  ├── postgres (database)
  ├── redis (cache)
  └── nats (message broker)
       ↓
Messaging Layer
  └── message_engine (email/sms)
       ↓
Application Layer
  ├── backend (GraphQL API)
  └── psychopomp (analytics)
       ↓
Presentation Layer
  └── frontend (web app)

Parallel:
  └── devtools (mailcatcher, cypress)
```

## Health Checks

All core services include health checks:
- **postgres**: `pg_isready -U legion`
- **redis**: `redis-cli ping`
- **nats**: HTTP health endpoint on port 8222

Services wait for dependencies to be healthy before starting.

## Volumes

### Persistent Volumes
- `postgres-data`: PostgreSQL database
- `redis-data`: Redis persistence

Data persists between container restarts. To reset:
```bash
just docker-down-clean  # Removes volumes
```

### Development Bind Mounts
When using `docker-compose.override.yml`:
- Backend source code → hot reload
- Frontend source code → hot reload
- Configuration files → live updates

## Networking

All services communicate via the `asq-network` bridge network:
- Service discovery via container names (e.g., `postgres`, `redis`)
- Isolated from host network by default
- Exposed ports bound to localhost only

## Troubleshooting

### Services won't start
```bash
# Check service logs
just docker-logs

# Check specific service
just docker-log backend

# Verify configuration
cd docker
docker compose --profile all config
```

### Port conflicts
```bash
# Check what's using the port
lsof -i :8000  # or whichever port

# Stop conflicting service or change port in docker-compose.yml
```

### Database issues
```bash
# Connect to postgres
just docker-exec postgres psql -U legion -d postgres

# Reset database
just docker-down-clean
just docker-up-backend
```

### Volume permission issues
```bash
# Check volume ownership
docker volume inspect docker_postgres-data

# Recreate volumes
just docker-down-clean
just docker-up-all
```

### Service not responding
```bash
# Check service health
just docker-ps

# Restart service
just docker-restart backend

# Rebuild from scratch
just docker-build backend
just docker-restart backend
```

## CI/CD Integration

This Docker configuration is used in CI/CD pipelines:
- `.github/workflows/` - GitHub Actions use these compose files
- Profile-based testing for different service combinations
- Image builds cached for faster deployments

## Migration from Old Compose Files

Old compose files in `apps/*/docker-compose.yml` are deprecated:
- ✅ **Use**: `docker/docker-compose.yml` (unified)
- ⚠️ **Deprecated**: `apps/backend/docker-compose.yml`
- ⚠️ **Deprecated**: `apps/frontend/docker-compose.yml`
- ⚠️ **Deprecated**: `services/psychopomp/docker-compose.yml`

The old files will be removed in a future release.

## Development Workflow

### Backend Development
```bash
# Start infrastructure + backend with hot-reload
just docker-up-backend

# Make code changes in apps/backend/backend/
# Changes auto-reload in container

# View logs
just docker-log backend
```

### Frontend Development
```bash
# Start full stack
just docker-up-frontend

# Access:
# - Frontend: http://localhost:3000
# - Backend API: http://localhost:8000
# - GraphQL Playground: http://localhost:8000/graphql
```

### Database Development
```bash
# Start just infrastructure
just docker-up infrastructure

# Run local backend against Docker postgres
cd apps/backend
just backend-test
```

### Email Testing
```bash
# Start mailcatcher
just docker-up devtools

# Access web UI: http://localhost:1080
# SMTP server: localhost:1025
```

## Best Practices

1. **Always use profiles**: Don't start services you don't need
2. **Use just commands**: Easier than remembering compose syntax
3. **Check logs first**: Most issues are visible in logs
4. **Keep .env up to date**: Environment variables change
5. **Clean up regularly**: `just docker-prune` to free space
6. **Use override files**: For personal configurations
7. **Never commit secrets**: Keep sensitive data in .env (gitignored)

## Further Reading

- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Docker Profiles](https://docs.docker.com/compose/profiles/)
- [Repository Documentation](../docs/)
- [Migration Plan](../asq-memory/MIGRATION_PLAN.md)

## Support

For issues or questions:
1. Check this README and troubleshooting section
2. Review service logs: `just docker-logs`
3. Check the codebase documentation in `docs/`
4. Ask the team in development chat

---

**Last Updated**: 2025-10-31
**Maintained by**: DevOps Team
