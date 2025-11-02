# https://github.com/cypress-io/cypress/blob/develop/.node-version
FROM ghcr.io/asd-engineering/asq-cypress:base_14.21.3_chrome_99

WORKDIR /cypress

RUN apt-get install gnupg2 -y

RUN wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | apt-key add -

RUN apt-get update && \
    apt-get install --no-install-recommends -y \
    docker \
    git \
    bash \
    openssh-client \
    ca-certificates \
    curl \
    make \
    g++ \
    && update-ca-certificates \
    # clean up
    && apt-get purge --auto-remove -y \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

ADD package.json package.json
ADD package-lock.json package-lock.json

RUN npm_config_cache=$(mktemp -d) npm install --force \
    && rm -rf $npm_config_cache \
    && ./node_modules/.bin/cypress verify

ADD cypress.config.ts cypress.config.ts
ADD ./config ./config
ADD ./locales ./locales
ADD ./cypress ./cypress
ADD tsconfig.json tsconfig.json
ADD webpack.config.ts webpack.config.ts

ADD docker-entrypoint.sh /docker-entrypoint.sh

RUN mkdir -p ~/.ssh/
RUN echo 'Host *\
    StrictHostKeyChecking no\n' \
    >> ~/.ssh/config

ENTRYPOINT ["/docker-entrypoint.sh"]
