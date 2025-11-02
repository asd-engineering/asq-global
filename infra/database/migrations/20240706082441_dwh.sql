-- migrate:up
set search_path to asq,public;

create type payoutstatus as enum (
    'COMPLETED',
    'DUPLICATED_PAYOUT',
    'DUPLICATED_REQUEST',
    'INVALID_HASH',
    'INVALID_PAYMENT',
    'PENDING'
    );

create table vendor_payout (
	payout_id serial primary key,
	payment_id varchar,
    payout_status payoutstatus,
    total_paid numeric,
    total_payout numeric,
    service_fee int,
    iban_number varchar,
    iban_name varchar,
    organisation_id int not null,
    finance_email varchar,
    recipient_name varchar,
    invoice_id varchar,
    order_id int not null,
    payload_hash varchar,
	ts_created timestamp with time zone default now(),
	ts_updated timestamp with time zone,
    constraint vendor_payout_organisation_id_fkey foreign key(organisation_id) references organisation(organisation_id) on delete set null,
    constraint vendor_payout_order_id_fkey foreign key(order_id) references "order"(order_id) on delete set null
);

-- manually copy records from dwh to the new table in production

create or replace function update_vendor_payout_hash()
    returns trigger
    as $$
declare
    _payload json;
begin
    -- generate hash and save to the temp table
    drop table if exists _temp_vendor_payout_hash_table;

    create temp table _temp_vendor_payout_hash_table as (
	    select  md5(
                    array_to_string(array_agg(md5_payout order by random()), ',')
                ) as payout_hash -- random order means, we need a few times to calculate possible md5
        ,       array_agg(id_n) as id_n -- pick random and use it to create field: contract_id i.e. id_n, id_a
        ,	    array_agg(id_a) as id_a -- pick random and use it to create field: contract_id  i.e. id_n, id_a
        --	,	ARRAY[unnest(array_agg(id_n::text)), unnest(array_agg(id_a::text))]
        from    (
                    select  payout_set
                    ,       id_n
                    ,       concat(100 + id_n)
                    ,       lower(chr(concat(100 + (id_n))::integer)) as id_a
                    --	, ascii(lower(
                    --		upper(chr(concat(100 + id)::integer))
                    --	)) - 100 as convert_back -- convert back
                    ,	    md5(payout_set) as md5_payout
                    from    (-- rank the columns
                                select  tcr.payout_set
                                ,	    row_number () over (order by 1) as id_n
                                from    (-- transpose columns to rows
                                            select  unnest(
	                                                    array[
	                                                        NEW.payout_id::text
                                                        ,   NEW.payment_id::text
                                                        ,   NEW.payout_status::text
                                                        ,   (NEW.total_payout::integer)::text -- prevent zero's at end
                                                        ,   NEW.service_fee::text
                                                        ,   NEW.iban_number::text
                                                        ,   NEW.iban_name::text
                                                        ,   NEW.organisation_id::text
                                                        ,   NEW.finance_email::text
                                                        ,   NEW.recipient_name::text
                                                        ,   NEW.invoice_id::text
                                                        ,   NEW.order_id::text
                                                        ,   (NEW.total_paid::integer)::text] -- prevent zero's at end
                                                    ) as payout_set
	                                    ) as tcr
                            ) as rtcr
                    join lateral (
	                        select -- example code, needs to be function and cleaned
	                            array[(array[1,2,3,4,5,6,7,8,9])[floor(random() * 9 + 1)]
	                            ,	(array[1,2,3,4,5,6,7,8,9])[floor(random() * 9 + 1)]
	                            ,	(array[1,2,3,4,5,6,7,8,9])[floor(random() * 9 + 1)]
	                            ,	(array[1,2,3,4,5,6,7,8,9])[floor(random() * 9 + 1)]
	                            ,	(array[1,2,3,4,5,6,7,8,9])[floor(random() * 9 + 1)]] as random_pick
                    ) ra on true
                    where   id_n = any(ra.random_pick)
                    group   by payout_set, id_n
        ) t
	);

    -- update payout record with generated hash
    update  vendor_payout vp
    set     payload_hash = (select payout_hash from _temp_vendor_payout_hash_table)
    where   vp.payout_id = NEW.payout_id;

    -- create payload
    select json_build_object(
        'payout_id', NEW.payout_id,
        'payment_id', NEW.payment_id,
        'payout_status', NEW.payout_status,
        'total_payout', NEW.total_payout,
        'service_fee', NEW.service_fee,
        'iban_number', NEW.iban_number,
        'iban_name', NEW.iban_name,
        'organisation_id', NEW.organisation_id,
        'finance_email', NEW.finance_email,
        'recipient_name', NEW.recipient_name,
        'invoice_id', NEW.invoice_id,
        'order_id', NEW.order_id,
        'total_paid', new.total_paid,
        'payload_hash', t.payout_hash,
        'id_n', t.id_n,
        'id_a', t.id_a
    )
    into _payload
    from _temp_vendor_payout_hash_table t;

    if found then
        perform pg_notify('payout_channel', _payload::text);
    end if;

    return null;
end
$$
language PLPGSQL;

-- Updates the vendor_payout hash and initiates the notify command
create trigger trigger_vendor_payout_inserted
    after insert on vendor_payout
    for each row
    execute procedure update_vendor_payout_hash();

drop table if exists payout_result_audit;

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

select set_pg_cron_jobs();

drop function if exists check_pending_payout_failure_reports;
drop function if exists check_pending_credit_note_reports;

drop trigger if exists trigger_send_payout_emails on payout_result_audit;
drop function if exists send_payout_emails();

drop table if exists payout_result_audit;

create or replace function complete_vendor_payout()
    returns trigger
    as $$
declare
    _payload json;
    vat_9_total decimal;
    vat_9_tax_total decimal;
    vat_21_total decimal;
    vat_21_tax_total decimal;
begin
    -- update related order state to `PAYOUT_COMPLETED`
    update  "order" o
    set     order_state = 'PAYOUT_COMPLETED'::orderstates
    where   o.order_id = NEW.order_id
    and     NEW.payout_status = 'COMPLETED'::payoutstatus;

    -- insert task_queue record to notify the vendor

    -- get the sum of all order item totals and VAT where the rate is 9%
    -- order_item_price here is a total item price (including quantity multiplication)
    select      round(sum(oi.order_item_price), 2) as items
    ,           round(sum(oi.order_item_price) * 0.09, 2) as vat
    into        vat_9_total
    ,           vat_9_tax_total
    from        order_item oi
    join        "order" o on o.order_id = oi.order_id
    join        vendor_payout vp on vp.order_id = o.order_id
    where       vp.payout_id = NEW.payout_id
    and         vp.payout_status = 'COMPLETED'::payoutstatus
    and         oi.vat_rate = 9
    order by    items desc;

    -- get the sum of all order item totals and VAT where the rate is 21%
    select      round(sum(oi.order_item_price), 2) as items
    ,           round(sum(oi.order_item_price) * 0.21, 2) as vat
    into        vat_21_total
    ,           vat_21_tax_total
    from        order_item oi
    join        "order" o on o.order_id = oi.order_id
    join        vendor_payout vp on vp.order_id = o.order_id
    where       vp.payout_id = NEW.payout_id
    and         vp.payout_status = 'COMPLETED'::payoutstatus
    and         oi.vat_rate = 21
    order by    items desc;

    -- generate email payload
    select      json_build_object(
                    'locale', lower(a.locale),
                    'name', a.first_name,
                    'email', o.finance_email,  -- recipient financial email address
                    'payout_amount', round(vp.total_payout::decimal, 2),
                    'recipient_name', vp.iban_name,
                    'recipient_address', g.address,  -- recipient financial address
                    'recipient_coc_number', o.coc,
                    'recipient_vat_number', o.vat_number,
                    'recipient_iban_number', vp.iban_number,
                    'booking_id', b.booking_id,
                    'invoice_id', i.invoice_id,
                    'invoice_ts_created', to_char(i.ts_created at time zone get_timezone(), 'DD/MM/YYYY'),
                    'order', json_build_object(
                        'order_subtotal', round(o1.order_subtotal::decimal, 2)
                    ),
                    'payer', json_build_object(
                        'full_name', concat(
                            coalesce(payer.first_name, booker.first_name),
                            ' ',
                            coalesce(payer.last_name, booker.last_name)
                         ),
                        'phone_number', coalesce(payer.phone, booker.phone),
                        'company_name', o1.order_meta ->> 'organisation_name',
                        'address', o1.order_meta ->> 'billing_address',
                        'company_coc_number', o1.order_meta ->> 'kvk_number'
                    ),
                    'order_items', array_to_json(
                        array_agg(
                            json_build_object(
                                'order_item_price', round(oi.order_item_price, 2),
                                'order_item_total_vat_excl', round((oi.order_item_price * oi.quantity)::decimal, 2),
                                'vat_rate', oi.vat_rate,
                                'quantity', oi.quantity,
                                'order_item_type', oi.order_item_type,
                                'space_name', case when oi.order_item_type = 'SPACE' then s.internal_name end,
                                'configuration_name', case when oi.order_item_type = 'CONFIGURATION' then (
                                    select  c.configuration_type
                                    from    configuration c
                                    where   c.configuration_id = oi.reference_id
                                ) end,
                                'max_guests', case when oi.order_item_type = 'CONFIGURATION' then (
                                    select  sc.max_guests
                                    from    space_configuration sc
                                    where   sc.configuration_id = oi.reference_id
                                    and     sc.space_id = s.space_id
                                ) end,
                                'service_name', case when oi.order_item_type not in ('SPACE', 'CONFIGURATION') then (
                                    select  ss.system_service_name
                                    from    system_service ss
                                    where   ss.system_service_id = oi.reference_id
                                ) end
                            )
                        )
                    ),
                    'vat_breakdown', json_build_object(
                        'vat_9', json_build_object(
                            'items_total', coalesce(vat_9_total, 0.0),
                            'vat_total', coalesce(vat_9_tax_total, 0.0),
                            'vat_rate', 9
                        ),
                        'vat_21', json_build_object(
                            'items_total', coalesce(vat_21_total, 0.0),
                            'vat_total', coalesce(vat_21_tax_total, 0.0),
                            'vat_rate', 21
                        )
                    ),
                    'utm_tags', json_build_object(
                        'utm_campaign', 'payout_credit_note',
                        'utm_id', 'payout_credit_note',
                        'utm_medium', 'email',
                        'utm_source', 'vendor'
                    )
                )
    into        _payload
    from        organisation o
    join        geo g on o.finance_geo_id = g.geo_id
    join        booking b on o.organisation_id = b.organisation_id
    join        "space" s on b.space_id = s.space_id
    join        "order" o1 on b.booking_id = o1.booking_id
    join        order_item oi on b.booking_id = oi.booking_id
    join        account_organisation_role aor on o.organisation_id = aor.organisation_id
    join        "role" r on aor.role_id = r.role_id
    join        account a on aor.account_id = a.account_id
    join        vendor_payout vp on vp.order_id = o1.order_id
    left join   invoice i on vp.invoice_id = i.invoice_id
    left join   rel_booking_account rba1 on rba1.booking_id = b.booking_id and rba1.relation_type = 'booker'
    left join   rel_booking_account rba2 on rba2.booking_id = b.booking_id and rba2.relation_type = 'payer'
    left join   account booker on booker.account_id = rba1.account_id
    left join   account payer on payer.account_id = rba2.account_id
    where       vp.payout_id = NEW.payout_id
    and         vp.payout_status = 'COMPLETED'::payoutstatus
    and         r.role_type = 'OWNER'::roletype
    group by    a.locale, a.first_name, o.finance_email, vp.total_payout, vp.iban_name, g.address, o.coc,
                o.vat_number, vp.iban_number, b.booking_id, i.invoice_id, i.ts_created, o1.order_subtotal,
                payer.first_name, payer.last_name, booker.first_name, booker.last_name, payer.phone, booker.phone,
                o1.order_meta;

    -- send message
    if found and _payload is not null then
        insert into task_queue(event_name, payload)
        values ('payout_credit_note', _payload)
        on conflict do nothing;
    end if;

    return null;
end
$$
language PLPGSQL;

-- Updates the order state and inserts task_queue record
create trigger trigger_vendor_payout_completed
    after update of payout_status on vendor_payout
    for each row
    when ( OLD.payout_status <> NEW.payout_status and NEW.payout_status = 'COMPLETED' )
    execute procedure complete_vendor_payout();

drop function send_payout_notification;

-- Check the conditions for payouts
create or replace function check_for_payouts()
returns void as $$
begin
    -- check for the pending payouts where the IBAN details are set by the vendor
    with _selected_pending_payouts as (
        select		distinct on (o.order_id)
                    oi.payment_id as payment_id
        ,           'PENDING'::payoutstatus as payout_status
        ,           o.total_paid
        ,           o.payout_total as total_payout
        ,           org.service_fee
        ,           ob.iban as iban_number
        ,           ob.bank_ascription as iban_name
        ,           org.organisation_id
        ,           org.finance_email
        ,           concat(a.first_name, ' ', a.last_name) as recipient_name
        ,           o.order_id
        from		"order" o
        join		booking b on b.booking_id = o.booking_id
        join        order_item oi on o.order_id = oi.order_id
        join		organisation org on org.organisation_id = b.organisation_id
        join		organisation_bank ob on ob.organisation_id = org.organisation_id
        left join   account_organisation_role aor on org.organisation_id = aor.organisation_id
        left join   account a on a.account_id = aor.account_id and aor.role_id = 1
        -- booking event must be passed or cancelled by the guest outside the cancellation deadline
        where		b.booking_status in ('CANCELLED', 'PASSED')
        -- order must be paid
        and			o.order_status = 'PAID'::orderstatuses
        -- there must be no disputes opened for a booking
        and			b.is_on_dispute is false
        -- deadline for dispute opening must be passed for bookings with PASSED status
        and			case when b.booking_status = 'PASSED' then o.ts_order_dispute_dl < now() else true end
        -- vendor organisation must have active and valid IBAN number
        and			ob.iban is not null
        and			ob.is_active is true
        and         oi.payment_id is not null
        -- payout must not be created for free bookings
        and         (
                        b.booking_meta -> 'coupon' ->> 'discount_percentage' is null
                        or
                        ((b.booking_meta -> 'coupon' ->> 'discount_percentage')::int != 100 and o.order_total > 0)
                    )
        -- booking must not be prospect
        and         (b.booking_meta ->> 'is_prospect_booking')::boolean is not true
    ),
    _inserted_invoice as (
        insert into invoice (invoice_type, order_id)
        select  'PAYOUT'::invoicetypes
        ,       s.order_id
        from    _selected_pending_payouts s
        where   not exists(
            select 1 from invoice i where i.order_id = s.order_id and i.invoice_type = 'PAYOUT'::invoicetypes
        )
        returning invoice_id, order_id
    ),
    inserted_payout_records as (
        insert into vendor_payout (
            payment_id, payout_status, total_paid, total_payout, service_fee, iban_number, iban_name, organisation_id,
            finance_email, recipient_name, order_id, invoice_id
        )
        select  p.*, i.invoice_id
        from    _selected_pending_payouts p
        left join _inserted_invoice i on i.order_id = p.order_id
        -- check there is no other payout for the same order been created
        where not exists(select 1 from vendor_payout p2 where p2.order_id = p.order_id)
        returning *
    )
    -- update order state
    update  "order" o
    set     order_state = 'PAYOUT_PENDING'::orderstates
    ,       ts_updated = now()  -- added
    from    inserted_payout_records ipr
    where   o.order_id = ipr.order_id;

    -- send IBAN is missing email where the IBAN details are NOT set by the vendor
    insert into task_queue(event_name, payload)
    select      'payout_details_submitted'
    ,           json_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'organisation_name', org.organisation_name
                ,   'space_name', s.space_name
                ,   'verification_link', concat(
                        l.scheme
                    ,   '://'
                    ,   l.host
                    ,   '?email_token='
                    ,   generate_email_token_and_notify(a.account_id)
                    ,	'&redirect_url='
                    ,	'/profile/payout/'
                    ,	'&utm_campaign=payout_details_submitted'
                    ,   '&utm_id=payout_details_submitted'
                    ,   '&utm_medium=email'
                    ,   '&utm_source=vendor'
                    )
                )
    from        "order" o
    join		booking b on b.booking_id = o.booking_id
    join		organisation org on org.organisation_id = b.organisation_id
    join        account_organisation_role aor on org.organisation_id = aor.organisation_id
    join        account a on a.account_id = aor.account_id and aor.role_id = 1 -- only vendor
    join        label l on true
    join        "space" s on b.space_id = s.space_id
    left join	organisation_bank ob on ob.organisation_id = org.organisation_id
    -- booking event must be passed or cancelled by the guest outside the cancellation deadline
    where		b.booking_status in ('CANCELLED', 'PASSED')
    -- order must be paid
    and			o.order_status = 'PAID'::orderstatuses
    -- there must be no disputes opened for a booking
    and			b.is_on_dispute is false
    -- deadline for dispute opening must be passed for bookings with PASSED status
    and			case when b.booking_status = 'PASSED' then o.ts_order_dispute_dl < now() else true end
    -- vendor organisation must not have active or valid IBAN number
    and			(
                    ob.iban is null
                    or
                    ob.is_active is not true
                )
    -- do not send emails for free bookings
    and         (
                    b.booking_meta -> 'coupon' ->> 'discount_percentage' is null
                    or
                    ((b.booking_meta -> 'coupon' ->> 'discount_percentage')::int != 100 and o.order_total > 0)
                )
    -- do not send emails for prospect bookings
    and         (b.booking_meta ->> 'is_prospect_booking')::boolean is not true
    -- send email only if wasn't sent before
    and        not exists(
                    select  1
                    from    task_queue tq
                    where   tq.event_name = 'payout_details_submitted'
                    and     tq.payload ->> 'email' = a.email
                );
end
$$
language PLPGSQL;

create or replace function send_payout_ready_analytics()
returns trigger as $$
begin
    -- the payload
    perform     pg_notify(
                    'payout_ready'::text
                ,   json_build_object(
                        'booking_id', b.booking_id,
                        'iban_number', vp.iban_number,
                        'paid_by_booker', vp.total_paid,
                        'payout_amount', vp.total_payout,
                        'recipient_name', vp.iban_name,
                        'settlement_date', to_char(i.ts_created at time zone 'Europe/Amsterdam', 'DD-MM-YYYY'),
                        'settlement_number', i.invoice_id
                    )::text
                )
    from        booking b
    join        "order" o on o.booking_id = b.booking_id
    join        vendor_payout vp on o.order_id = vp.order_id
    join        invoice i on o.order_id = i.order_id
    where       o.order_id = NEW.order_id
    and         i.invoice_type = 'PAYOUT'::invoicetypes
    and         i.invoice_id = vp.invoice_id;

    return null;
end
$$
language PLPGSQL;

-- migrate:down

create or replace function send_payout_ready_analytics()
returns trigger as $$
begin
    -- the payload
    perform     pg_notify(
                    'payout_ready'::text
                ,   json_build_object(
                        'booking_id', b.booking_id,
                        'iban_number', p.iban_number,
                        'paid_by_booker', o.total_paid,
                        'payout_amount', p.payout_amount,
                        'recipient_name', p.iban_name,
                        'settlement_date', to_char(i.ts_created at time zone 'Europe/Amsterdam', 'DD-MM-YYYY'),
                        'settlement_number', i.invoice_id
                    )::text
                )
    from        booking b
    join        "order" o on o.booking_id = b.booking_id
    join        payout p on o.order_id = p.order_id
    join        invoice i on o.order_id = i.order_id
    where       o.order_id = NEW.order_id
    and         i.invoice_type = 'PAYOUT'::invoicetypes
    and         i.invoice_id = p.invoice_id;

    return null;
end
$$
language PLPGSQL;

-- Check the conditions for payouts
create or replace function check_for_payouts()
returns void as $$
declare
    max_payout_id int;
begin
    -- define max payout ID
    select  coalesce(max(payout_id) + 1, 1)
    into    max_payout_id
    from    payout;

    -- check for the pending payouts where the IBAN details are set by the vendor
    with _selected_pending_payouts as (
        select		distinct on (o.order_id)
                    oi.payment_id as payment_id
        ,           o.total_paid as amount_paid
        ,           o.payout_total as payout_amount
        ,           org.service_fee
        ,           ob.iban as iban_number
        ,           ob.bank_ascription as iban_name
        ,           org.organisation_id
        ,           org.finance_email
        ,           a.first_name as recipient_name
        ,           case when o.payment_link is not null then 'paid' end payment_status
        ,           o.order_id
        from		"order" o
        join		booking b on b.booking_id = o.booking_id
        join        order_item oi on o.order_id = oi.order_id
        join		organisation org on org.organisation_id = b.organisation_id
        join		organisation_bank ob on ob.organisation_id = org.organisation_id
        left join   account_organisation_role aor on org.organisation_id = aor.organisation_id
        left join   account a on a.account_id = aor.account_id and aor.role_id = 1
        -- booking event must be passed or cancelled by the guest outside the cancellation deadline
        where		b.booking_status in ('CANCELLED', 'PASSED')
        -- order must be paid
        and			o.order_status = 'PAID'::orderstatuses
        -- there must be no disputes opened for a booking
        and			b.is_on_dispute is false
        -- deadline for dispute opening must be passed for bookings with PASSED status
        and			case when b.booking_status = 'PASSED' then o.ts_order_dispute_dl < now() else true end
        -- vendor organisation must have active and valid IBAN number
        and			ob.iban is not null
        and			ob.is_active is true
        and         oi.payment_id is not null
        -- payout must not be created for free bookings
        and         (
                        b.booking_meta -> 'coupon' ->> 'discount_percentage' is null
                        or
                        ((b.booking_meta -> 'coupon' ->> 'discount_percentage')::int != 100 and o.order_total > 0)
                    )
        -- booking must not be prospect
        and         (b.booking_meta ->> 'is_prospect_booking')::boolean is not true
    ),
    _inserted_invoice as (
        insert into invoice (invoice_type, order_id)
        select  'PAYOUT'::invoicetypes
        ,       s.order_id
        from    _selected_pending_payouts s
        where   not exists(
            select 1 from invoice i where i.order_id = s.order_id and i.invoice_type = 'PAYOUT'::invoicetypes
        )
        returning invoice_id, order_id
    ),
    inserted_payout_records as (
        insert into payout (
            payout_id, payment_id, amount_paid, payout_amount, service_fee, iban_number, iban_name, organisation_id,
            finance_email, recipient_name, payment_status, order_id, invoice_id
        )
        select  max_payout_id, p.*, i.invoice_id
        from    _selected_pending_payouts p
        left join _inserted_invoice i using(order_id)
        -- check there is no other payout for the same order been created
        where not exists(select 1 from payout p2 where p2.order_id = p.order_id)
        returning *
    )
    -- update order state
    update  "order" o
    set     order_state = 'PAYOUT_PENDING'::orderstates
    ,       ts_updated = now()  -- added
    from    inserted_payout_records ipr
    where   o.order_id = ipr.order_id;

    -- send IBAN is missing email where the IBAN details are NOT set by the vendor
    insert into task_queue(event_name, payload)
    select      'payout_details_submitted'
    ,           json_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'organisation_name', org.organisation_name
                ,   'space_name', s.space_name
                ,   'verification_link', concat(
                        l.scheme
                    ,   '://'
                    ,   l.host
                    ,   '?email_token='
                    ,   generate_email_token_and_notify(a.account_id)
                    ,	'&redirect_url='
                    ,	'/profile/payout/'
                    ,	'&utm_campaign=payout_details_submitted'
                    ,   '&utm_id=payout_details_submitted'
                    ,   '&utm_medium=email'
                    ,   '&utm_source=vendor'
                    )
                )
    from        "order" o
    join		booking b on b.booking_id = o.booking_id
    join		organisation org on org.organisation_id = b.organisation_id
    join        account_organisation_role aor on org.organisation_id = aor.organisation_id
    join        account a on a.account_id = aor.account_id and aor.role_id = 1 -- only vendor
    join        label l on true
    join        "space" s on b.space_id = s.space_id
    left join	organisation_bank ob on ob.organisation_id = org.organisation_id
    -- booking event must be passed or cancelled by the guest outside the cancellation deadline
    where		b.booking_status in ('CANCELLED', 'PASSED')
    -- order must be paid
    and			o.order_status = 'PAID'::orderstatuses
    -- there must be no disputes opened for a booking
    and			b.is_on_dispute is false
    -- deadline for dispute opening must be passed for bookings with PASSED status
    and			case when b.booking_status = 'PASSED' then o.ts_order_dispute_dl < now() else true end
    -- vendor organisation must not have active or valid IBAN number
    and			(
                    ob.iban is null
                    or
                    ob.is_active is not true
                )
    -- do not send emails for free bookings
    and         (
                    b.booking_meta -> 'coupon' ->> 'discount_percentage' is null
                    or
                    ((b.booking_meta -> 'coupon' ->> 'discount_percentage')::int != 100 and o.order_total > 0)
                )
    -- do not send emails for prospect bookings
    and         (b.booking_meta ->> 'is_prospect_booking')::boolean is not true
    -- send email only if wasn't sent before
    and        not exists(
                    select  1
                    from    task_queue tq
                    where   tq.event_name = 'payout_details_submitted'
                    and     tq.payload ->> 'email' = a.email
                );
end
$$
language PLPGSQL;

drop trigger if exists trigger_vendor_payout_completed on vendor_payout;
drop function if exists complete_vendor_payout();

create table payout_result_audit (
    payout_result_audit_id serial not null,
    payout_result_id int not null,
    recipients varchar[],
    is_sent boolean default false,
    ts_created timestamp with time zone default now(),
    ts_updated timestamp with time zone,
    constraint payout_result_audit_pkey primary key (payout_result_audit_id)
);

create or replace function send_payout_emails()
returns trigger as $$
declare
    success_payload json;
    failure_payload json;
    vat_9_total decimal;
    vat_9_tax_total decimal;
    vat_21_total decimal;
    vat_21_tax_total decimal;
begin
    -- generate message payload for failed payout (this will not happen without Soteria service running)
    select      jsonb_agg(
                    json_build_object(
                        'locale', lower(a.locale),
                        'phone', a.phone,
                        'order_id', p.order_id,
                        'payout_status', pr.payout_status
                    )
                )
    into        failure_payload
    from        account a
    join        payout_result pr on NEW.payout_result_id = pr.payout_result_id
    join        payout p on p.payout_id = pr.payout_id
    where       a.is_admin is true and a.phone is not null
    and         pr.is_completed is false
    and         pr.payout_status::text != 'COMPLETED';

    -- send message
    if found and failure_payload is not null then
        insert into task_queue(event_name, payload)
        values ('payout_failure', payload)
        on conflict do nothing;

        update  payout_result_audit pra
        set     is_sent = true
        where   pra.payout_result_id = NEW.payout_result_id;
    end if;

    -- get the sum of all order item totals and VAT where the rate is 9%
    -- order_item_price here is a total item price (including quantity multiplication)
    select      round(sum(oi.order_item_price), 2) as items
    ,           round(sum(oi.order_item_price) * 0.09, 2) as vat
    into        vat_9_total
    ,           vat_9_tax_total
    from        order_item oi
    join        "order" o on o.order_id = oi.order_id
    join        payout p on p.order_id = o.order_id
    join        payout_result pr on pr.payout_id = p.payout_id
    where       pr.payout_result_id = NEW.payout_result_id
    and         pr.is_completed is true
    and         pr.payout_status::text = 'COMPLETED'
    and         oi.vat_rate = 9
    order by    items desc;

    -- get the sum of all order item totals and VAT where the rate is 21%
    select      round(sum(oi.order_item_price), 2) as items
    ,           round(sum(oi.order_item_price) * 0.21, 2) as vat
    into        vat_21_total
    ,           vat_21_tax_total
    from        order_item oi
    join        "order" o on o.order_id = oi.order_id
    join        payout p on p.order_id = o.order_id
    join        payout_result pr on pr.payout_id = p.payout_id
    where       pr.payout_result_id = NEW.payout_result_id
    and         pr.is_completed is true
    and         pr.payout_status::text = 'COMPLETED'
    and         oi.vat_rate = 21
    order by    items desc;

    -- generate message payload for successful payout
    select      json_build_object(
                    'locale', lower(a.locale),
                    'name', a.first_name,
                    'email', o.finance_email,  -- recipient financial email address
                    'payout_amount', round(p.payout_amount::decimal, 2),
                    'recipient_name', p.iban_name,
                    'recipient_address', g.address,  -- recipient financial address
                    'recipient_coc_number', o.coc,
                    'recipient_vat_number', o.vat_number,
                    'recipient_iban_number', p.iban_number,
                    'booking_id', b.booking_id,
                    'invoice_id', i.invoice_id,
                    'invoice_ts_created', to_char(i.ts_created at time zone get_timezone(), 'DD/MM/YYYY'),
                    'order', json_build_object(
                        'order_subtotal', round(o1.order_subtotal::decimal, 2)
                    ),
                    'payer', json_build_object(
                        'full_name', concat(
                            coalesce(payer.first_name, booker.first_name),
                            ' ',
                            coalesce(payer.last_name, booker.last_name)
                         ),
                        'phone_number', coalesce(payer.phone, booker.phone),
                        'company_name', o1.order_meta ->> 'organisation_name',
                        'address', o1.order_meta ->> 'billing_address',
                        'company_coc_number', o1.order_meta ->> 'kvk_number'
                    ),
                    'order_items', array_to_json(
                        array_agg(
                            json_build_object(
                                'order_item_price', round(oi.order_item_price, 2),
                                'order_item_total_vat_excl', round((oi.order_item_price * oi.quantity)::decimal, 2),
                                'vat_rate', oi.vat_rate,
                                'quantity', oi.quantity,
                                'order_item_type', oi.order_item_type,
                                'space_name', case when oi.order_item_type = 'SPACE' then s.internal_name end,
                                'configuration_name', case when oi.order_item_type = 'CONFIGURATION' then (
                                    select  c.configuration_type
                                    from    configuration c
                                    where   c.configuration_id = oi.reference_id
                                ) end,
                                'max_guests', case when oi.order_item_type = 'CONFIGURATION' then (
                                    select  sc.max_guests
                                    from    space_configuration sc
                                    where   sc.configuration_id = oi.reference_id
                                    and     sc.space_id = s.space_id
                                ) end,
                                'service_name', case when oi.order_item_type not in ('SPACE', 'CONFIGURATION') then (
                                    select  ss.system_service_name
                                    from    system_service ss
                                    where   ss.system_service_id = oi.reference_id
                                ) end
                            )
                        )
                    ),
                    'vat_breakdown', json_build_object(
                        'vat_9', json_build_object(
                            'items_total', coalesce(vat_9_total, 0.0),
                            'vat_total', coalesce(vat_9_tax_total, 0.0),
                            'vat_rate', 9
                        ),
                        'vat_21', json_build_object(
                            'items_total', coalesce(vat_21_total, 0.0),
                            'vat_total', coalesce(vat_21_tax_total, 0.0),
                            'vat_rate', 21
                        )
                    ),
                    'utm_tags', json_build_object(
                        'utm_campaign', 'payout_credit_note',
                        'utm_id', 'payout_credit_note',
                        'utm_medium', 'email',
                        'utm_source', 'vendor'
                    )
                )
    into        success_payload
    from        organisation o
    join        geo g on o.finance_geo_id = g.geo_id
    join        booking b on o.organisation_id = b.organisation_id
    join        "space" s on b.space_id = s.space_id
    join        "order" o1 on b.booking_id = o1.booking_id
    join        order_item oi on b.booking_id = oi.booking_id
    join        account_organisation_role aor on o.organisation_id = aor.organisation_id
    join        "role" r on aor.role_id = r.role_id
    join        account a on aor.account_id = a.account_id
    join        payout p on p.order_id = o1.order_id
    join        payout_result pr on pr.payout_id = p.payout_id
    left join   invoice i on p.invoice_id = i.invoice_id
    left join   rel_booking_account rba1 on rba1.booking_id = b.booking_id and rba1.relation_type = 'booker'
    left join   rel_booking_account rba2 on rba2.booking_id = b.booking_id and rba2.relation_type = 'payer'
    left join   account booker on booker.account_id = rba1.account_id
    left join   account payer on payer.account_id = rba2.account_id
    where       pr.payout_result_id = NEW.payout_result_id
    and         pr.is_completed is true
    and         pr.payout_status::text = 'COMPLETED'
    and         r.role_type = 'OWNER'::roletype
    group by    a.locale, a.first_name, o.finance_email, p.payout_amount, p.iban_name, g.address, o.coc,
                o.vat_number, p.iban_number, b.booking_id, i.invoice_id, i.ts_created, o1.order_subtotal,
                payer.first_name, payer.last_name, booker.first_name, booker.last_name, payer.phone, booker.phone,
                o1.order_meta;

    -- send message
    if found and success_payload is not null then
        insert into task_queue(event_name, payload)
        values ('payout_credit_note', success_payload)
        on conflict do nothing;

        update  payout_result_audit pra
        set     is_sent = true
        where   pra.payout_result_id = NEW.payout_result_id;
    end if;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_send_payout_emails
after insert on payout_result_audit
for each row
execute procedure send_payout_emails();

drop trigger if exists trigger_vendor_payout_inserted on vendor_payout;
drop function if exists update_vendor_payout_hash();

drop table if exists vendor_payout;
drop type if exists payoutstatus;

-- Check the `payout_result` table for pending credit note reports
-- this function is in charge of detecting the payout results which were completed successfully
create or replace function check_pending_credit_note_reports()
returns void as $$
begin
    -- get completed payout results
    with _selected_pending_reports as (
        select      pr.payout_result_id, p.order_id
        from        payout_result pr
        join        payout p on p.payout_id = pr.payout_id
        left join   payout_result_audit pra on pra.payout_result_id = pr.payout_result_id
        where       pra.payout_result_id is null
        and         pr.is_completed is true
    ),
    -- insert a `payout_result_audit` record to trigger vendor notification
    _inserted_audit_record as (
        insert into payout_result_audit (payout_result_id, recipients)
        select      spr.payout_result_id
        ,           array_remove(array_agg(o.finance_email), null) as recipients
        from        _selected_pending_reports spr
        ,           organisation o
        join        booking b on o.organisation_id = b.organisation_id
        join        "order" o1 on b.booking_id = o1.booking_id
        where       o1.order_id = spr.order_id
        group by	spr.payout_result_id
    )
    -- update related order state to `PAYOUT_COMPLETED`
    update  "order" o
    set     order_state = 'PAYOUT_COMPLETED'::orderstates
    from    _selected_pending_reports spr
    where   o.order_id = spr.order_id;
end
$$
language PLPGSQL;

-- Check the `payout_result` table for pending payout failure reports
-- this function is in charge of detecting the payout results which are not completed
-- due to failures in Soteria service
create or replace function check_pending_payout_failure_reports()
returns void as $$
begin
    -- get failed payout results
    with _selected_pending_reports as (
        select      pr.payout_result_id, p.order_id
        from        payout_result pr
        join        payout p on p.payout_id = pr.payout_id
        left join   payout_result_audit pra on pra.payout_result_id = pr.payout_result_id
        where       pra.payout_result_id is null
        and         pr.is_completed is false
    ),
    _inserted_audit_record as (
        -- insert a `payout_result_audit` record to trigger admin notification
        insert into payout_result_audit (payout_result_id, recipients)
        select      spr.payout_result_id
        ,           array_remove(array_agg(a.phone), null) as recipients
        from        account a
        ,           _selected_pending_reports spr
        where		a.is_admin is true
        group by	spr.payout_result_id
    )
    -- update related order state to `PAYOUT_FAILED`
    update  "order" o
    set     order_state = 'PAYOUT_FAILED'::orderstates
    from    _selected_pending_reports spr
    where   o.order_id = spr.order_id;
end
$$
language PLPGSQL;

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

select set_pg_cron_jobs();
