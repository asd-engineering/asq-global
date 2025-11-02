# k6s
Performance and load testing with k6s

## Installation

**Linux**

`bash scripts/install_k6.sh`

**Docker**

`docker pull loadimpact/k6`

## Examples

**Local K6**
`k6 run -e HOST_NAME=http://localhost:8000 src/tests/backend/rest/venue_find_empty.js`

**Dockerized K6 (draft)**

1. use: --add-host="localhost:172.30.192.1"
2. docker run --add-host="localhost:172.30.192.1" -v $PWD/src:/src -i loadimpact/k6 run -e HOST_NAME=http://localhost:8000 /src/tests/backend/rest/venue_find_empty.js

Docker add-host: https://www.learn2torials.com/thread/how-to-access-localhost-from-docker-container

# Generating load tests

## OpenAPI spec

docker run --rm -v ${PWD}:/local openapitools/openapi-generator-cli generate -i /local/swagger.json  -g k6 -o /local/src/tests/swagger
