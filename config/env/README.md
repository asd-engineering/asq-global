# ASQ Global Environment Configuration

This directory contains environment variable templates and documentation for all services in the ASQ Global monorepo.

## Configuration Strategy

Each service maintains its own configuration files in its directory, but this central location documents:
- Common environment variables shared across services
- Service-specific variable naming conventions

## Environment Files by Service

### Backend (apps/backend)
- Config location: `apps/backend/config/`
- Format: YAML (`config.yaml`)
- Key variables: See `backend.env.example`

### Frontend (apps/frontend)
- Config location: `apps/frontend/`
- Format: `.env` files
- Key variables: See `frontend.env.example`

### Message Engine (services/message-engine)
- Config location: Environment variables only
- Format: Shell environment
- Key variables: See `message-engine.env.example`

### Psychopomp (services/psychopomp)
- Config location: `services/psychopomp/config/`
- Format: YAML (`config.yaml`)
- Key variables: See `psychopomp.env.example`

## Common Variables Across Services

### Database Configuration
```bash
# PostgreSQL connection
POSTGRES_USER=legion
POSTGRES_PASSWORD=password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=postgres
DATABASE_URL=postgresql://legion:password@localhost:5432/postgres
```

### Redis Configuration
```bash
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=1
REDIS_URL=redis://localhost:6379
```

### NATS Messaging
```bash
NATS_HOST=localhost
NATS_PORT=4222
```

### Email Configuration (ASQ Global)
```bash
POSTMARK_API_KEY=your-api-key
POSTMARK_API_URL=https://api.postmarkapp.com/
DEFAULT_FROM_EMAIL=admin@asq.global
DEFAULT_ASQ_FINANCE_EMAIL=finance@asq.global
CONTACT_EMAIL=help@asq.global
```

### SMS Configuration (ASQ Global)
```bash
SPRYNGSMS_API_KEY=your-api-key
SPRYNGSMS_API_URL=https://rest.spryngsms.com/v1
SMS_SENDER="ASQ Global"
```

### Application URLs
```bash
SITE_URL=http://localhost:3000
BACKEND_URL=http://localhost:8000
FRONTEND_URL=http://localhost:3000
```

## Local Development

For local development, copy example files to their target locations:

```bash
# Backend
cp apps/backend/config/local.example/config.yaml apps/backend/config/local/config.yaml

# Frontend
cp apps/frontend/.env.example.local apps/frontend/.env.local

# Psychopomp
cp services/psychopomp/config/local.example/config.yaml services/psychopomp/config/local/config.yaml
```

Edit the copied files with your local credentials and API keys.

## Production Configuration

Production environments should:
1. Use secret management (SOPS, Vault, or cloud provider secrets)
2. Never commit actual credentials to git
3. Use environment-specific overrides
4. Rotate API keys regularly

## Testing Configuration

CI/CD environments use service containers with test credentials:
- Database: `test_user:test_password@localhost:5432/test_db`
- Redis: `redis://localhost:6379`
- Email: Sandbox keys or mock services
