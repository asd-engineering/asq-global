# Install frontend dependencies with npm.
frontend-install:
    cd apps/frontend && npm install

# Run frontend lint.
frontend-lint:
    cd apps/frontend && npm run lint

# Start the frontend development server (runs openapi-to-graphql and vue dev server).
# Note: Requires swagger.yaml file in docs/asq-api-docs/
frontend-serve:
    cd apps/frontend && npm run serve

# Start only the Vue dev server without openapi-to-graphql (use when docs are not available).
frontend-serve-simple:
    cd apps/frontend && npm run _serve

# Start the frontend in production mode with pm2.
frontend-start:
    cd apps/frontend && npm run start

# Build the frontend for production.
frontend-build:
    cd apps/frontend && npm run build

# Generate GraphQL schema from OpenAPI swagger.yaml.
frontend-generate-schema:
    cd apps/frontend && npm run generate-schema

# Generate TypeScript types from GraphQL schema.
frontend-generate-types:
    cd apps/frontend && npm run generate-types

# Sync submodules and regenerate schema + types (full sync).
frontend-sync:
    cd apps/frontend && npm run sync
