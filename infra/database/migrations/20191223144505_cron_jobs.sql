-- migrate:up
-- Set cron jobs only for postgres database
set search_path to asq,public;

create or replace function set_pg_cron_jobs()
    returns void
    language 'plpgsql'
    volatile
    as $BODY$
declare
    database_name text;
begin
    database_name := (select current_database());

    if database_name = 'postgres' or database_name = 'dev' then truncate cron.job;
        with _functions ("function", "schedule") as (
            values (
                -- Check if booking reservation is over
                $$ select * from booking_check_for_reservation_dl(); $$,
                -- cron schedule (every minute)
                '* * * * *'
            ),
            (
                -- Check if host approval deadline is over
                $$ select * from order_check_for_host_approval_dl(); $$,
                -- cron schedule (every minute)
                '* * * * *'
            ),
            (
                -- Check if booking event is passed
                $$ select * from booking_check_event_passed(); $$,
                -- cron schedule (every minute)
                '* * * * *'
            ),
            -- (
                -- Check if offer deadline is over (NOT IMPLEMENTED YET)
                -- $$ select * from order_check_for_offer_validity_dl(); $$
                -- Check if guest approval deadline is over (NOT IMPLEMENTED YET)
                -- $$ select * from order_check_for_customer_approval_dl(); $$,
                -- cron schedule (every minute)
                -- '* * * * *'
            -- ),
            (
                -- Check if payout system generated any errors (NOT IMPLEMENTED YET)
                -- $$ select * from check_pending_payout_failure_reports(); $$ ||
                -- Check if payout is completed
                $$ select * from check_pending_credit_note_reports(); $$,
                -- cron schedule (every minute)
                '* * * * *'
            ),
            (
                -- Check if there are any completed bookings pending for payout
                $$ select * from check_for_payouts(); $$,
                -- cron schedule (every hour)
                '0 * * * *'
            ),
            (
                -- Check if day overview is ready for the vendor
                $$ select * from notify_day_overview(); $$,
                -- cron schedule (every day at midnight)
                '0 0 * * *'
            ),
            (
                -- Check if post payment booking has payment overdue
                $$ select * from send_payment_overdue_emails(); $$,
                -- cron schedule (every day at 9 am and 9 pm)
                '0 9 * * *'
            )
        ),
        settings (nodename, nodeport, database, username)
        as (
            values (
                'localhost'
            ,   (select inet_server_port())::int
            ,   (select current_database())::text
            ,   (select current_user)::text)
        )
        insert into cron.job (schedule, command, nodename, nodeport, database, username)
            select  f.schedule
            ,       f.function
            ,       s.nodename
            ,       s.nodeport
            ,       s.database
            ,       s.username
            from    settings s
            ,       _functions f;

    end if;
end;
$BODY$;

select set_pg_cron_jobs ();

-- Truncate cron.job table if exists
create or replace function truncate_job_table_if_exists ()
    returns void
    language plpgsql
    as $$
begin
    perform 1
    from    information_schema.tables
    where   table_name = 'job';

    if found then truncate cron.job;

    end if;
end
$$;

-- migrate:down
drop function set_pg_cron_jobs;

select truncate_job_table_if_exists ();

drop function truncate_job_table_if_exists;
