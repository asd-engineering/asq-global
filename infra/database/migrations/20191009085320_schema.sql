-- migrate:up
CREATE SCHEMA IF NOT EXISTS asq;

GRANT USAGE ON SCHEMA asq TO legion;

ALTER USER legion SET search_path TO asq,public,cron;

-- migrate:down

DROP SCHEMA asq cascade;
