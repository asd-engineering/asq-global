# syntax=docker/dockerfile:experimental
from python:3.11.6-slim-bullseye AS compile-image

copy requirements.txt requirements.txt

RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake \
    g++ \
    make \
    ca-certificates \
    wget \
    git \
    libzmq3-dev \
    python3-lxml \
    && pip3 install --user --no-cache-dir -r requirements.txt \
    && apt-get purge --auto-remove -y \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN cd /tmp \
    && wget http://download.redis.io/redis-stable.tar.gz \
    && tar xvzf redis-stable.tar.gz \
    && cd redis-stable \
    && make \
    && cp src/redis-cli /usr/local/bin/ \
    && chmod 755 /usr/local/bin/redis-cli

from python:3.11.6-slim-bullseye

COPY --from=compile-image /root/.local /root/.local
COPY --from=compile-image /usr/local/bin/redis-cli /usr/local/bin/redis-cli

ENV PATH=/root/.local/bin:$PATH
