FROM ruby:3.0-alpine

WORKDIR /srv

RUN apk add --no-cache \
    build-base \
    sqlite-dev

RUN gem install mailcatcher

EXPOSE 1080 1025

CMD ["mailcatcher", "--foreground", "--smtp-ip=0.0.0.0", "--http-ip=0.0.0.0"]
