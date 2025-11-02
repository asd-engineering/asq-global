const express = require('express');
const createHandler = require('graphql-http/lib/use/express').createHandler;
const { createGraphQLSchema } = require('openapi-to-graphql');
const fs = require('fs');
const path = require('path');
const yaml = require('js-yaml');

const oasFile = path.resolve(__dirname, '../../docs/asq-api-docs/swagger.yaml');

/**
 * Returns content of read JSON/YAML file.
 *
 * @param  {string} path Path to file to read
 * @return {object}      Content of read file
 */
function readFile(path) {
  if (/json$/.test(path)) {
    return JSON.parse(fs.readFileSync(path, 'utf8'));
  } else if (/yaml$/.test(path) || /yml$/.test(path)) {
    return yaml.load(fs.readFileSync(path, 'utf8'));
  } else {
    throw new Error(
      `Failed to parse JSON/YAML. Ensure file '${path}' has the correct extension (i.e. ".json", ".yaml", or ".yml").`
    );
  }
}

async function main(oas) {
  const _oas = readFile(oas);

  // generate schema:
  const { schema, report } = await createGraphQLSchema(_oas, {
    fillEmptyResponses: true,
    operationIdFieldNames: true,
    baseUrl: process.env.GRAPHQL_OPENAPI_TO_SERVER
  });

  // server schema:
  const app = express();
  app.use(
    '/graphql',
    createHandler({ schema })
    // after migration from express-graphql (deprecated), the in-browser schema playground is not available at localhost:3777/graphql anymore
  );
  app.listen(3777);

  console.log(
    `\n ${JSON.stringify(report)} \n Listening on http://localhost:3777/graphql`
  );
}
main(oasFile).then(); // .catch(error => console.log(error)); // oas loaded / constructed someplace else
