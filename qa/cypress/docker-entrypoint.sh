#!/bin/bash

_directorURL="https://director.cypress.asq.global"
_frontendURL="http://frontend:3000"
_backendURL="http://backend:8000"
_mailCatcherURL="http://mailcatcher:1080"

director_URL="${DIRECTOR_URL:-$_directorURL}"
frontendURL="${FRONTEND_URL:-$_frontendURL}"
backendURL="${BACKEND_URL:-$_backendURL}"
mailCatcherURL="${MAILCATCHER_URL:-$_mailCatcherURL}"

function set_environment() {
  find ./config/ ./package.json ./cypress.json -type f -name "*.json"\
    -exec sed -i "s+http://localhost:3000+${frontendURL:?}+g" '{}' \; \
    -exec sed -i "s+http://localhost:8000+${backendURL:?}+g" '{}' \; \
    -exec sed -i "s+http://localhost:1080+${mailCatcherURL:?}+g" '{}' \;
}

# Expect all env settings to be set.
if [ -z $FRONTEND_URL ] || [ -z $BACKEND_URL ] || [ -z $MAILCATCHER_URL ]; then 
  echo "Oneof FE,BE or ME are undefined:'$FRONTEND_URL' and '$BACKEND_URL' and '$MAILCATCHER_URL'";
else 
  echo "Updating FE,BE and ME to:'$frontendURL' and '$backendURL' and '$mailCatcherURL'"; 
  set_environment
fi

# Use docker defaults
if ! [ -z $DEFAULT_DOCKER ]; then
  echo "Setting defaults for FE,BE and ME to:'$frontendURL' and '$backendURL' and '$mailCatcherURL'"; 
  set_environment
fi

# Use docker defaults
if ! [ -z $SET_DIRECTOR ]; then
  sed -i -e "s|api_url:.*$|api_url: $director_URL/ |g" ~/.cache/Cypress/*/Cypress/resources/app/packages/server/config/app.yml
  cat ~/.cache/Cypress/*/Cypress/resources/app/packages/server/config/app.yml
fi

bash
