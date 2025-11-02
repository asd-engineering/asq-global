#!/bin/sh

director_URL="${DIRECTOR_URL:-$_directorURL}"
missing_key=""
DEFAULT_SERVER_INSTANCE_ID=0
DEFAULT_MANDATORY_SERVICES_STATE=1  # enabled by default
DEFAULT_SENTRY_DSN='https://fa828becc7d34f87a932740827909b22@o359376.ingest.sentry.io/4505549535903744'
DEFAULT_SMARTLOOK_KEY=''
DEFAULT_FACEBOOK_APP_ID=''
DEFAULT_TIMEZONE='Europe/Amsterdam'

find ./dist/  -type f \( -name "*.js" -or -name "*.json" \) \
  -exec sed -i "s+%%STORYBLOK_PUBLIC_KEY%%+${STORYBLOK_PUBLIC_KEY:?}+g" '{}' \; \
  -exec sed -i "s+%%STORYBLOK_DRAFT_KEY%%+${STORYBLOK_DRAFT_KEY:?}+g" '{}' \; \
  -exec sed -i "s+%%FACEBOOK_APP_ID%%+${FACEBOOK_APP_ID:-DEFAULT_FACEBOOK_APP_ID}+g" '{}' \; \
  -exec sed -i "s+%%SITE_URL%%+${SITE_URL:?}+g" '{}' \; \
  -exec sed -i "s+%%TIMEZONE%%+${TIMEZONE:-DEFAULT_TIMEZONE}+g" '{}' \; \
  -exec sed -i "s+%%PUBLIC_API_URL%%+${PUBLIC_API_URL:?}+g" '{}' \; \
  -exec sed -i "s+%%PUBLIC_WS_URL%%+${PUBLIC_WS_URL:?}+g" '{}' \; \
  -exec sed -i "s+%%PUBLIC_GRAPHQL_WS_URL%%+${PUBLIC_GRAPHQL_WS_URL:?}+g" '{}' \; \
  -exec sed -i "s+%%GRAPHQL_URL%%+${GRAPHQL_URL:?}+g" '{}' \; \
  -exec sed -i "s+%%GRAPHQL_URL_PROXY%%+${GRAPHQL_URL_PROXY:?}+g" '{}' \; \
  -exec sed -i "s+%%STREAM_CHAT_TOKEN%%+${STREAM_CHAT_TOKEN:?}+g" '{}' \; \
  -exec sed -i "s+%%DEFAULT_LOCALE%%+${DEFAULT_LOCALE:?}+g" '{}' \; \
  -exec sed -i "s+%%PUBLIC_GOOGLE_PLACES_API_KEY%%+${PUBLIC_GOOGLE_PLACES_API_KEY:?}+g" '{}' \; \
  -exec sed -i "s+%%SERVER_INSTANCE_ID%%+${SERVER_INSTANCE_ID:-DEFAULT_SERVER_INSTANCE_ID}+g" '{}' \; \
  -exec sed -i "s+%%DISABLE_PRO_ICONS%%+${DISABLE_PRO_ICONS:?}+g" '{}' \; \
  -exec sed -i "s+%%ENABLE_MANDATORY_SERVICES%%+${ENABLE_MANDATORY_SERVICES:-DEFAULT_MANDATORY_SERVICES_STATE}+g" '{}' \; \
  -exec sed -i "s+%%SMARTLOOK_KEY%%+${SMARTLOOK_KEY:-DEFAULT_SMARTLOOK_KEY}+g" '{}' \; \
  -exec sed -i "s+%%ENABLE_SENTRY_LOGS%%+${ENABLE_SENTRY_LOGS:-1}+g" '{}' \; \
  -exec sed -i "s+%%SENTRY_DSN%%+${SENTRY_DSN:-DEFAULT_SENTRY_DSN}+g" '{}' \; \

# Disallow robots on dev server
if [ "${SITE_URL}" = "https://dev.asq.global" ]; then
    echo "User-agent: *" > ./dist/robots.txt
    echo "Disallow: /" >> ./dist/robots.txt
fi

# Get the current year
current_year=$(date +%Y)

# Set the Expires value to the end of the current year
expires_value="$current_year-12-31T10:59:59.000Z"

# Replace the Expires value in the security.txt file
find ./dist/  -type f \( -name "security.txt" \) \
  -exec sed -i "s/Expires:.*/Expires: $expires_value/g" security.txt \;

pm2-runtime ecosystem.config.js

echo "The site url ${SITE_URL}"
echo "The public api url ${PUBLIC_API_URL}"
echo "The public websocket uri ${PUBLIC_WS_URL}"
echo "The public GraphQL websocket uri ${PUBLIC_GRAPHQL_WS_URL}"
echo "The public websocket uri ${SERVER_API_URL}"
echo "The Graphql server is running at ${GRAPHQL_URL}"
echo "The Graphql proxy-server is running at ${GRAPHQL_URL_PROXY}, forwarding to ${GRAPHQL_OPENAPI_TO_SERVER}"

SERVER_VAR='{"SERVER_PORT":"%s","NODE_ENV":"%s","DEFAULT_LOCALE":"%s","STORYBLOK_PUBLIC_KEY":"%s","STORYBLOK_DRAFT_KEY":"%s","STORYBLOK_DRAFT_KEY":"%s"}\n'
printf "$SERVER_VAR" "$SERVER_PORT" "$NODE_ENV" "$DEFAULT_LOCALE" "$STORYBLOK_PUBLIC_KEY" "$STORYBLOK_DRAFT_KEY" "$STREAM_CHAT_TOKEN"
