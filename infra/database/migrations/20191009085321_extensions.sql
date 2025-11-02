-- migrate:up
SET search_path TO asq;

create extension if not exists postgis;
create extension if not exists pgcrypto;

-- https://github.com/citusdata/pg_cron/issues/89
-- https://github.com/citusdata/pg_cron/issues/36
-- ToDo: Before production requires reimplementation as databasename will change
-- Install pg_cron extension only for postgres database

create or replace function install_pg_cron_extension ()
    returns void
    language 'plpgsql'
    volatile
    as $BODY$
declare
    database_name text;
begin
    database_name := (
        select
            current_database());
    if database_name = 'postgres' or database_name = 'dev' then
        create extension if not exists pg_cron;
        end if;
end;
$BODY$;

select
    install_pg_cron_extension ();

create extension if not exists plpython3u;

create extension pg_trgm;

-- migrate:down

drop extension pg_trgm;

drop extension postgis cascade;

drop schema if exists tiger;

drop schema if exists tiger_data;

drop schema if exists topology;

drop extension pgcrypto;

drop extension if exists pg_cron cascade;

drop function install_pg_cron_extension;

drop extension if exists plpython3u cascade;
