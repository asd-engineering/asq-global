FROM node:14.21.3-alpine3.17 as installer

WORKDIR /modules

COPY apps/frontend/package.json package.json
COPY apps/frontend/package-lock.json package-lock.json

RUN npm install --production

FROM node:14.21.3-alpine3.17

ENV NODE_ENV=production
WORKDIR /app

COPY --from=installer /modules/node_modules /app/node_modules
COPY apps/frontend/ecosystem.config.js ecosystem.config.js
COPY apps/frontend/openapi.js openapi.js
COPY apps/frontend/.env.example.server .env
COPY apps/frontend/src/server src/server
COPY docs/asq-api-docs asq-api-docs
COPY apps/frontend/dist dist

EXPOSE 80 443

ENV SERVER_HOST=0.0.0.0
ENV SERVER_PORT=80

COPY apps/frontend/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh
RUN ln -s /usr/local/bin/docker-entrypoint.sh /

# Alias pm2
RUN ln -s $PWD/node_modules/pm2/bin/pm2 /usr/bin/pm2
RUN ln -s $PWD/node_modules/pm2/bin/pm2-runtime /usr/bin/pm2-runtime

# Here we replace client-side environment variables and start the server
ENTRYPOINT ["/docker-entrypoint.sh"]
