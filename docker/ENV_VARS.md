# Docker Build Environment Variables

This document describes the environment variable system for configuring Docker builds in the ASQ Global monorepo.

## Overview

The monorepo uses a centralized `.env` file at the root level to configure Docker build arguments. This approach provides:

- **Centralized configuration**: All version pins and build settings in one place
- **Environment-specific builds**: Different settings for development, staging, production
- **Flexible version management**: Easy to update dependency versions
- **Developer onboarding**: Copy `.env.example` to get started quickly

## How It Works

1. **justfile loads .env automatically**: The root `justfile` has `set dotenv-load` which automatically loads variables from `.env`
2. **docker-compose passes build args**: Build arguments are passed from `.env` to Docker Compose
3. **Dockerfiles receive ARGs**: Dockerfiles use `ARG` with defaults to receive these values

## Setup for New Developers

```bash
# Copy the example environment file
cp scripts/.env.example .env

# Customize if needed (optional - defaults work fine)
vim .env

# Build all images with environment variables
just docker-build-all
```

## PostgreSQL Backend Image Variables

These variables control the PostgreSQL Docker image build (`infra/docker-images/docker-postgresql-backend/`):

### Extension Versions

```bash
# PostgreSQL Performance Extensions
VERSION_PG_QUALSTATS=1.0.9           # Query statistics
VERSION_PG_STAT_KCACHE=REL2_1_1      # Kernel cache statistics
VERSION_HYPOPG=1.1.3                  # Hypothetical indexes
VERSION_PG_WAIT_SAMPLING=1.1.1        # Wait event sampling
VERSION_POWA_ARCHIVIST=4.0.0beta1     # Performance monitoring
```

### PostgreSQL Components

```bash
# Leave empty to use latest available from Alpine repositories
# Or specify exact version like "11.7-r0" to pin
VERSION_POSTGRESQL_CONTRIB=           # PostgreSQL contrib modules
VERSION_POSTGRESQL_PLPYTHON=          # PL/Python extension
VERSION_PYTHON3=                      # Python 3 runtime
VERSION_PYTHON3_DEV=                  # Python 3 development headers
```

### Geospatial Libraries

```bash
VERSION_GEOS=3.8.0                    # Geometry Engine
VERSION_GDAL=3.0.2                    # Geospatial Data Abstraction Library
VERSION_PROJ=6.2.1                    # Cartographic Projections Library
VERSION_POSTGIS=3.1.0alpha1           # PostGIS extension
VERSION_PG_CRON=1.2.0                 # Cron job scheduling for PostgreSQL
```

## Python Backend Image Variables

These variables control the Python backend base image (`infra/docker-images/docker-python-backend/`):

```bash
PYTHON_VERSION=3.11.6                 # Python version
```

## Version Pinning Strategy

### When to Pin Versions

**Pin versions when:**
- You need reproducible builds across environments
- A specific version is required for compatibility
- You want to prevent unexpected updates

**Use latest (empty string) when:**
- You want the most recent security updates
- Version conflicts occur with pinned versions
- You're okay with minor version changes

### Example: Pinning a Version

```bash
# In .env
VERSION_POSTGRESQL_CONTRIB=11.7-r0
```

### Example: Using Latest

```bash
# In .env
VERSION_POSTGRESQL_CONTRIB=
```

## How Docker Compose Passes Variables

From `docker/docker-compose.yml`:

```yaml
postgres:
  build:
    args:
      - VERSION_PG_QUALSTATS=${VERSION_PG_QUALSTATS:-1.0.9}
      - VERSION_POSTGRESQL_CONTRIB=${VERSION_POSTGRESQL_CONTRIB:-}
```

The syntax `${VAR:-default}` means:
- If `VAR` is set in `.env`, use that value
- If `VAR` is not set or empty, use `default`

## How Dockerfiles Receive Variables

From `infra/docker-images/docker-postgresql-backend/Dockerfile`:

```dockerfile
# Receive build argument with default
ARG VERSION_PG_QUALSTATS=1.0.9

# Convert to ENV for use in RUN commands
ENV VERSION_PG_QUALSTATS=${VERSION_PG_QUALSTATS}

# Use in conditional installation
RUN apk add --no-cache \
    $(if [ -n "$VERSION_POSTGRESQL_CONTRIB" ]; then \
        echo "postgresql-contrib==$VERSION_POSTGRESQL_CONTRIB"; \
    else \
        echo "postgresql-contrib"; \
    fi)
```

## Troubleshooting

### Build fails with "unsatisfiable constraints"

This means the pinned version is no longer available in Alpine repositories.

**Solution**: Remove the version pin (set to empty string) to use the latest available version:

```bash
# In .env
VERSION_POSTGRESQL_CONTRIB=
```

### Variables not being loaded

1. Verify `.env` exists at the root: `ls -la .env`
2. Check justfile has dotenv-load: `grep dotenv-load justfile`
3. Rebuild without cache: `just docker-build-clean postgres`

### Different behavior between local and CI

Ensure your CI system loads the `.env` file or sets the environment variables explicitly.

## Adding New Variables

1. **Add to scripts/.env.example**:
   ```bash
   # New Extension
   VERSION_NEW_EXTENSION=1.0.0
   ```

2. **Update docker-compose.yml**:
   ```yaml
   postgres:
     build:
       args:
         - VERSION_NEW_EXTENSION=${VERSION_NEW_EXTENSION:-1.0.0}
   ```

3. **Update Dockerfile**:
   ```dockerfile
   ARG VERSION_NEW_EXTENSION=1.0.0
   ENV VERSION_NEW_EXTENSION=${VERSION_NEW_EXTENSION}
   ```

4. **Copy to .env**:
   ```bash
   cp scripts/.env.example .env
   ```

## Files Modified

- **scripts/.env.example**: Template with all available variables
- **.env**: Your local configuration (gitignored)
- **docker/docker-compose.yml**: Passes build args to Dockerfiles
- **infra/docker-images/docker-postgresql-backend/Dockerfile**: Receives build args
- **infra/docker-images/docker-python-backend/Dockerfile**: Receives build args

## Best Practices

1. **Never commit .env**: It's gitignored for a reason
2. **Always update .env.example**: When adding new variables
3. **Use defaults wisely**: Set sensible defaults in Dockerfiles
4. **Document variables**: Add comments explaining what each variable controls
5. **Test without pins first**: Try empty values before pinning versions
