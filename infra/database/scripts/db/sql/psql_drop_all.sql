-- -- Drop all tables in current schema
-- DROP EXTENSION postgis cascade;
-- -- PGPASSWORD=password psql -U legion -d dev -h 127.0.0.1 -f scripts/psql_drop_all.sql
-- DO $$ DECLARE
--     r RECORD;
-- BEGIN
--     FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = current_schema()) LOOP
--         EXECUTE 'DROP TABLE IF EXISTS ' || quote_ident(r.tablename) || ' CASCADE';
--     END LOOP;
-- END $$;
-- -- Drop all user generated types for current schema.
-- DO $$ DECLARE
--     r RECORD;
-- BEGIN
--     FOR r IN (
-- 			SELECT
-- --				 n.nspname as schema,
-- 				t.typname as data_type
-- 			FROM        pg_type t
-- 			LEFT JOIN   pg_catalog.pg_namespace n ON n.oid = t.typnamespace
-- 			WHERE       (t.typrelid = 0 OR (SELECT c.relkind = 'c' FROM pg_catalog.pg_class c WHERE c.oid = t.typrelid))
-- 			AND     NOT EXISTS(SELECT 1 FROM pg_catalog.pg_type el WHERE el.oid = t.typelem AND el.typarray = t.oid)
-- 			AND     n.nspname NOT IN ('pg_catalog', 'information_schema')
-- 			AND		n.nspname = current_schema()
--     ) LOOP
--         EXECUTE 'DROP TYPE IF EXISTS ' || quote_ident(r.data_type);
--     END LOOP;
-- END $$;

drop schema asq cascade;
drop schema public cascade;

create schema asq;
create schema public;
