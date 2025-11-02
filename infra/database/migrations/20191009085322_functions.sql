-- migrate:up
set search_path to asq,public;

-- eventnames
create type eventnames as enum (
    'admin_added',
    'admin_removed',
    'booking_cancelled_by_customer',
    'booking_cancelled_by_customer_with_refund',
    'booking_cancelled_by_customer_without_refund',
    'booking_cancelled_by_host',
    'booking_expired',
    'booking_passed',
    'booking_refunded',
    'booking_reservation_is_expiring',
    'booking_request_approved',
    'booking_request_cancelled',
    'booking_request_created_for_customer',
    'booking_request_created_for_host',
    'booking_request_declined',
    'booking_request_expired_for_customer',
    'booking_request_expired_for_host',
    'booking_unpaid',
    'change_request_cancelled_by_customer',  -- new event
    'change_request_cancelled_by_host',  -- new event
    'change_request_created_for_customer',  -- new event
    'change_request_created_for_host',  -- new event
    'change_request_declined',  -- new event
    'change_request_expired_for_customer',  -- new event
    'change_request_expired_for_host',  -- new event
    'day_overview',
    'direct_booking_created',
    'email_token_generated',
    'first_organisation_created',
    'first_space_created',
    'first_venue_created',
    'login_email_verification',
    'login_sms_verification',
    'offer_accepted',
    'order_paid',
    'organisation_banned',
    'organisation_rating_critical',
    'payment_invoice',
    'payout_credit_note',
    'payout_details_submitted',
    'payout_failure',
    'phone_verification',
    'post_payment_confirmation_for_host',
    'post_payment_overdue',
    'post_payment_overdue_coming',
    'post_payment_request_approved',
    'proof_of_payment', -- new event
    'prospect_request_approved_for_guest',
    'prospect_request_approved_for_host',
    'prospect_request_created_for_customer',
    'prospect_request_created_for_host',
    'prospect_request_unsubscribed_for_host',
    'refund_invoice',
    'signup_email_verification',
    'space_activated',
    'space_agenda_is_not_synchronized',
    'team_membership_invitation',
    'update_location_details',
    'update_organisation_details',
    'update_profile',
    'update_space_details',
    'welcome_email'
    );

-- Return a config as json
create or replace function config ()
    returns jsonb
    language 'plpgsql'
    immutable
    as $BODY$
declare
    job_manager_config constant jsonb := '{
     "customer_approval_interval_hr": 24
 }';
begin
    return job_manager_config;
end;
$BODY$;

create or replace function config (variadic path_array text[])
    returns text
    language 'plpgsql'
    immutable
    as $BODY$
begin
    -- Return selected object as text (instead of json or jsonb)
    return jsonb_extract_path_text(config (), variadic path_array);
end;
$BODY$;

-- Return a single random character from symbols
create or replace function random_char ()
    returns text
    as $$
    with symbols (
        characters
) as (
        values ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'))
    select
        string_agg(substr(characters, (random() * length(characters) + 1)::INTEGER, 1), '')
    from
        symbols
$$
language sql;

-- Create a trigger function that takes no arguments.
-- Trigger functions automatically have OLD, NEW records
-- and TG_TABLE_NAME as well as others.

create or replace function unique_venue_hash ()
    returns trigger
    as $$
    -- Declare the variables we'll be using.
declare
    key TEXT;
    qry TEXT;
    found TEXT;
begin
    -- generate the first part of a query as a string with safely
    -- escaped table name, using || to concat the parts
    qry := 'SELECT venue_hash FROM ' || quote_ident(TG_TABLE_NAME) || ' WHERE venue_hash=';
    -- This loop will probably only run once per call until we've generated
    -- millions of ids.
    loop
        -- Generate our string bytes and re-encode as a base64 string.
        key := encode(gen_random_bytes(6), 'base64');
        -- Base64 encoding contains 2 URL unsafe characters by default.
        -- The URL-safe version has these replacements.
        key := replace(key, '/', random_char ());
        -- url safe replacement
        key := replace(key, '+', random_char ());
        -- url safe replacement
        -- Concat the generated key (safely quoted) with the generated query
        -- and run it.
        -- SELECT venue_hash FROM "venue" WHERE venue_hash='blahblah' INTO found
        -- Now "found" will be the duplicated id or NULL.
        execute qry || quote_literal(key) into found;
        -- Check to see if found is NULL.
        -- If we checked to see if found = NULL it would always be FALSE
        -- because (NULL = NULL) is always FALSE.
        if length(key) = 8 and found is null then
            -- If we didn't find a collision then leave the LOOP.
            EXIT;
        end if;
        -- We haven't EXITed yet, so return to the top of the LOOP
        -- and try again.
    end loop;
    -- NEW and OLD are available in TRIGGER PROCEDURES.
    -- NEW is the mutated row that will actually be INSERTed.
    -- We're replacing id, regardless of what it was before
    -- with our key variable.
    NEW.venue_hash = key;
    -- The RECORD returned here is what will actually be INSERTed,
    -- or what the next trigger will get if there is one.
    return NEW;
end;
$$
language 'plpgsql';

create or replace function unique_channel_id ()
    returns trigger
    as $$
declare
    channel_id varchar;
begin
    select 	md5(
                NEW.chat_type::text ||
                coalesce(NEW.organisation_id, 0)::text ||
                NEW.account_id::text ||
                coalesce(NEW.entity_id, 0)::text ||
                NEW.chat_user_id::text
            )::varchar into channel_id;

    NEW.channel_id = channel_id;
    return NEW;
end;
$$
language 'plpgsql';

-- slugify
create or replace function slugify (texte varchar)
    returns VARCHAR
    as $$
declare
    result varchar;
begin
    -- Add formtat to special case
    result := replace(texte, 'æ', '');
    result := replace(result, 'œ', '');
    result := replace(result, '€', '');
    result := replace(result, '$', '');
    result := replace(result, '£', '');
    result := replace(result, '¥', '');
    result := replace(result, 'ño', '');
    result := replace(result, 'ÑO', '');
    result := replace(result, 'Ño', '');
    result := replace(result, 'ñO', '');
    result := replace(result, '.', '-dot-');
    result := replace(result, '&', '-amp-');
    result := regexp_replace(translate(replace(lower(result), ' ', '-'), 'áàâãäåāăąÁÂÃÄÅĀĂĄèééêëēĕėęěĒĔĖĘĚìíîïìĩīĭÌÍÎÏÌĨĪĬóôõöōŏőÒÓÔÕÖŌŎŐùúûüũūŭůÙÚÛÜŨŪŬŮçÇÿ&,.ñÑ', 'aaaaaaaaaaaaaaaaaeeeeeeeeeeeeeeeiiiiiiiiiiiiiiiiooooooooooooooouuuuuuuuuuuuuuuuccy_--nn'), E'[^\\w -]', '', 'g');
    result := regexp_replace(result, '--', '-', 'g');
    result := regexp_replace(result, '_', '', 'g');
    return result;
end;
$$
language PLPGSQL;

-- Slug create from venue_name
create or replace function set_venue_slug ()
    returns trigger
    language plpgsql
    as $$
declare
    v_slug text;
begin
    select
        slugify (NEW.venue_name) into v_slug;
    NEW.venue_slug := v_slug;
    NEW.venue_url := '/' || NEW.venue_hash || '/' || v_slug;
    return NEW;
end
$$;

-- Slug update from the new venue_name
create or replace function update_venue_slug ()
    returns trigger
    as $$
begin
    update
        venue
    set
        venue_slug = slugify (venue_name)
    where
        venue_id = OLD.venue_id;
    return null;
end
$$
language PLPGSQL;

-- Venue URL update from the new venue_slug
create or replace function update_venue_url ()
    returns trigger
    as $$
begin
    update
        venue
    set
        venue_url = '/' || OLD.venue_hash || '/' || NEW.venue_slug
    where
        venue_id = OLD.venue_id;
    return null;
end
$$
language PLPGSQL;

-- Space URL, reference and name create
create or replace function set_space_calculated_details ()
    returns trigger
    language plpgsql
    as $$
declare
    v_name text;
    s_ref text;
    v_url text;
begin
    select
        v.venue_name,
        v.venue_url into v_name,
        v_url
    from
        venue v
    where
        v.venue_id = NEW.venue_id;
    select
        coalesce(((
            select
                max(space_reference)
            from space
        where
            venue_id = NEW.venue_id)::INT + 1)::TEXT, NEW.venue_id::TEXT || '01') into s_ref;
    NEW.space_name := v_name || ' #' || s_ref;
    NEW.space_reference := s_ref;
    NEW.space_url := v_url || '/' || s_ref;
    return NEW;
end
$$;

-- Space name update after the parent venue name change
create or replace function update_child_spaces_names ()
    returns trigger
    as $$
begin
    update
        space
    set
        space_name = NEW.venue_name || ' #' || space.space_reference
    where
        venue_id = OLD.venue_id;
    return null;
end
$$
language PLPGSQL;

-- Space URL update after the parent venue URL change
create or replace function update_child_spaces_urls ()
    returns trigger
    as $$
begin
    update
        space
    set
        space_url = NEW.venue_url || '/' || space.space_reference
    where
        venue_id = OLD.venue_id;
    return null;
end
$$
language PLPGSQL;

-- Space deactivation after the parent venue deactivated
create or replace function deactivate_space_labels ()
    returns trigger
    as $$
begin
    update  "space" s
    set     is_active = false
    ,       ts_updated = now()
    where   s.venue_id = NEW.venue_id;
    return null;
end
$$
language PLPGSQL;

-- Order ts_customer_approval_dl update after the order_state was changed on CUSTOMER_APPROVAL
create or replace function update_ts_customer_approval_dl()
    returns trigger
    as $$
begin
    update  "order"
    set     ts_customer_approval_dl = (now() at time zone 'utc') + interval '1 hour' * (
                select  config ('customer_approval_interval_hr')
            )::int
    where   NEW.order_id = OLD.order_id;
    return  NEW;
end
$$
language PLPGSQL;

-- Check booking reservation column (gets executed every minute by a cron job):
create or replace function booking_check_for_reservation_dl()
returns void as $$
begin
    -- mark bookings as expired (except post payment)
    -- expired reservations block start
    with _expired_bookings as (
        select  booking_id
        ,       origin_id
        from    booking
        where   ts_reservation_end < now() -- expired reservations
        and     booking_status = 'PENDING'::bookingstatuses
        and     is_afterpay_requested is false
    ),
    updated_order_items as (
        update      order_item oi
        set         order_item_status = 'EXPIRED'::orderitemstatuses
        ,           ts_updated = now()
        from        _expired_bookings b
        where       oi.booking_id = b.booking_id
    ),
    updated_order as (
        update      "order" o
        set         order_status = 'EXPIRED'::orderstatuses
        ,           order_state = 'EXPIRED'::orderstates
        ,           is_deleted = b.origin_id is not null
        ,           ts_updated = now()
        from        _expired_bookings b
        where       o.booking_id = b.booking_id
    )
    update      booking b
    set         booking_status = 'EXPIRED'::bookingstatuses
    ,           is_deleted = b2.origin_id is not null
    ,           ts_updated = now()
    from        _expired_bookings b2
    where       b.booking_id = b2.booking_id;
    -- expired reservations block end

    -- send booking expiration reminder to the guest
    -- reminders block start
    perform     send_reservation_is_expiring_email(b.booking_id)
    from        booking b
    join        "order" o on b.booking_id = o.booking_id
    left join   task_queue tq on tq.event_name = 'booking_reservation_is_expiring'::eventnames::text
    and         b.booking_id = (tq.payload ->> 'booking_id')::int
    where       b.booking_status = 'PENDING'::bookingstatuses
    and         o.order_state = 'PAYMENT_PENDING'::orderstates -- send reminders only for payment pending bookings
    and         b.reservation_time >= 2880 -- send reminders only for bookings which were reserved at least for 2 days ahead
    and         b.is_afterpay_requested is false
    and         (b.booking_meta ->> 'is_prospect_booking')::boolean is not true
    and         extract(
                    epoch from (b.ts_reservation_end - now())
                ) / 3600 < 24 -- send reminders only if there is less than 1 day before the reservation runs out
    and         tq.task_id is null; -- check if the reminder hasn't already been sent
    -- reminders block end
end
$$
language PLPGSQL;

-- Change the booking and order status to `PASSED` when event is finished
create or replace function booking_check_event_passed()
    returns void as $$
begin
    -- get passed bookings
    with _passed_bookings(booking_id, booking_end, is_afterpay_requested, order_id) as (
        select  b.booking_id, b.booking_end, b.is_afterpay_requested, o.order_id -- updated
        from    booking b
        join    "order" o on b.booking_id = o.booking_id
        where   b.booking_end <= now()
        and     (
                    b.booking_status = 'PAID'::bookingstatuses
                    or (b.is_afterpay_requested is true and b.booking_status = 'PENDING'::bookingstatuses)
                ) -- updated
    ),
    updated_order as (
        update      "order" o
        set         ts_order_dispute_dl = b.booking_end + interval '1 hour' * o.order_dispute_th
        ,           order_status = case when (b.is_afterpay_requested is true) then
                        'PASSED'::orderstatuses
                    else o.order_status end
        ,           ts_payment_expiration_dl = case when (b.is_afterpay_requested is true) then
                        now() + interval '2 weeks'
                    else o.ts_payment_expiration_dl end
        ,           ts_updated = now()
        from        _passed_bookings b
        where       o.order_id = b.order_id
    ),
    inserted_invoice as (
        insert into invoice(invoice_type, order_id)
        select  'INVOICE'::invoicetypes
        ,       b.order_id
        from    _passed_bookings b
        where   not exists(
                    select  1
                    from    invoice i
                    where   i.order_id = b.order_id
                    and     i.invoice_type = 'INVOICE'::invoicetypes
                )
    )
    update      booking b
    set         booking_status = 'PASSED'::bookingstatuses
    ,           ts_updated = now()
    from        _passed_bookings b2
    where       b.booking_id = b2.booking_id;

    -- send final invoice to the booker and payer after 24 hours from the booking event end
    insert into task_queue(event_name, payload)
    select  'payment_invoice'
    ,       jsonb_set(
                tq.payload,
                '{invoice}',
                (
                    select  jsonb_build_object(
                                'order_id', o.order_id,
                                'invoice_id', i.invoice_id,
                                'ts_created', to_char(i.ts_created, 'DD/MM/YYYY'),
                                'invoice_type', i.invoice_type,
                                'invoice_year', i.invoice_year,
                                'invoice_month', i.invoice_month,
                                'payout_status', null,
                                'invoice_number', i.invoice_number
                            )
                    from    invoice i
                    where   i.invoice_type = 'INVOICE'::invoicetypes
                    and     i.order_id = o.order_id
                    limit   1
                )::jsonb
            )
    from    task_queue tq
    join    booking b on tq.payload -> 'order' -> 'booking' ->> 'booking_id' = b.booking_id::text
    join    "order" o on b.booking_id = o.booking_id
    where   tq.event_name = 'proof_of_payment'
    and     b.booking_end + interval '24 hours' <= now()
    and     b.booking_status = 'PASSED'::bookingstatuses
    and     b.is_afterpay_requested is false
    and     not exists (
                select  1
                from    task_queue tq2
                where   tq2.event_name = 'payment_invoice'
                and     tq2.payload -> 'invoice' ->> 'invoice_type' = 'INVOICE'
                and     tq2.payload -> 'order' -> 'booking' ->> 'booking_id' = b.booking_id::text
            );
end
$$
language PLPGSQL;

-- After host approval deadline runs out set the booking status to EXPIRED
-- and create a task_queue record to send an email to the host
create or replace function order_check_for_host_approval_dl()
returns void as $$
begin
    -- fetch all expired booking requests
    with _expired_bookings as (
        select  o.booking_id
        ,       o.order_id
        ,       b.origin_id
        from    "order" o
        join    booking b on o.booking_id = b.booking_id
        where   o.ts_host_approval_dl < now()
        and     o.order_state = 'HOST_APPROVAL'::orderstates
        and     o.order_status not in ('PAID', 'DRAFT', 'CANCELLED', 'EXPIRED')
    ),
    updated_order as (
        update  "order" o
        set     order_status = 'EXPIRED'::orderstatuses
        ,       order_state = 'EXPIRED'::orderstates
        ,       is_on_change_mode = false
        ,       is_deleted = b.origin_id is not null
        ,       ts_updated = now()
        from    _expired_bookings b
        where   o.order_id = b.order_id
    ),
    updated_order_items as (
        update  order_item oi
        set     order_item_status = 'EXPIRED'::orderitemstatuses
        ,       ts_updated = now()
        from    _expired_bookings b
        where   oi.order_id = b.order_id
    )
    update  booking b
    set     booking_status = 'EXPIRED'::bookingstatuses
    ,       is_on_change_mode = false
    ,       is_deleted = b2.origin_id is not null
    ,       can_be_edited = false
    ,       ts_updated = now()
    from    _expired_bookings b2
    where   b.booking_id = b2.booking_id;
end
$$
language PLPGSQL;

-- After customer approval deadline runs out set the booking status to EXPIRED
create or replace function order_check_for_customer_approval_dl()
returns void as $$
begin
    with _expired_bookings as (
        select  booking_id
        ,       order_id
        from    "order" o
        where   o.ts_customer_approval_dl is not null
        and     o.ts_customer_approval_dl < now()
        and     o.order_state = 'CUSTOMER_APPROVAL'::orderstates
        and     o.order_status = 'PENDING'::orderstatuses
    ),
    updated_order as (
        update  "order" o
        set     order_status = 'EXPIRED'::orderstatuses
        ,       order_state = 'EXPIRED'::orderstates  -- added line
        ,       ts_updated = now()
        from    _expired_bookings b
        where   o.order_id = b.order_id
    ),
    updated_order_items as (
        update  order_item oi
        set     order_item_status = 'EXPIRED'::orderitemstatuses
        ,       ts_updated = now()
        from    _expired_bookings b
        where   oi.booking_id = b.booking_id
    )
    update  booking b
    set     booking_status = 'EXPIRED'::bookingstatuses
    ,       ts_updated = now()
    from    _expired_bookings b2
    where   b.booking_id = b2.booking_id;
end
$$
language PLPGSQL;

-- Set the booking status to expired when the offer validity deadline runs out
create or replace function order_check_for_offer_validity_dl()
returns void as $$
begin
    with _selected_expired_offers as (
        select  o.order_id, o.booking_id
        from    "order" o
        where   o.ts_offer_validity_dl is not null
        and     o.ts_offer_validity_dl < now()  -- updated line
        and     o.order_status not in ('PAID','CANCELLED','EXPIRED','DRAFT')
    ),
    updated_order as (
        update      "order" o
        set         order_status = 'EXPIRED'::orderstatuses
        ,           order_state = 'EXPIRED'::orderstates  -- added line
        ,           ts_updated = now()  -- updated line
        from        _selected_expired_offers o2
        where       o.order_id = o2.order_id
    ),
    updated_order_items as (
        update      order_item oi
        set         order_item_status = 'EXPIRED'::orderitemstatuses
        ,           ts_updated = now()  -- updated line
        from        _selected_expired_offers o
        where       oi.order_id = o.order_id
    )
    update      booking b
    set         booking_status = 'EXPIRED'::bookingstatuses
    ,           ts_updated = now()  -- updated line
    from        _selected_expired_offers b2
    where       b.booking_id = b2.booking_id;
end
$$
language PLPGSQL;

-- Set only one default space configuration
create or replace function set_unique_default_space_configuration ()
    returns trigger
    as $$
begin
    update
        space_configuration
    set
        is_default = false
    where
        space_id = NEW.space_id
        and configuration_id <> NEW.configuration_id;
    return NEW;
end;
$$
language plpgsql;

create or replace function change_venue_label_status()
    returns trigger
    as $$
begin
    update  venue v
    set     is_active = true
    ,       ts_updated = now()
    where   (
                select  count(space_id)
                from    "space"
                where   venue_id = NEW.venue_id
            ) = 1
    and     v.venue_id = NEW.venue_id;

    return NEW;
end;
$$
language plpgsql;

create or replace function check_if_venue_exists (_id integer)
    returns boolean
    as $func$
declare
    result boolean;
begin
    select
        true into result
    from
        venue
    where
        venue_id = _id;
    if not FOUND then
        RAISE no_data_found;
    end if;
    return result;
end
$func$
language plpgsql;

create or replace function check_if_space_exists (_id integer)
    returns boolean
    as $func$
declare
    result boolean;
begin
    select
        true into result
    from
        space
    where
        space_id = _id;
    if not FOUND then
        RAISE no_data_found;
    end if;
    return result;
end
$func$
language plpgsql;

-- Insert or update event_notification record with day_overview event name
create or replace function notify_day_overview()
returns void as $$

begin
    insert into event_notification (account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type,
                                        event_status)
    select a.account_id, v.venue_id, null as space_id, o.organisation_id, null as booking_id, 'day_overview', 'NOTIFICATION', 'EXPIRED'
    from account a
    left join account_organisation_role aor on a.account_id = aor.account_id
    left join organisation o on aor.organisation_id = o.organisation_id
    left join role r on aor.role_id = r.role_id
    left join venue v on o.organisation_id = v.organisation_id
    where venue_id is not null
    and r.role_type = 'OWNER'
    on conflict (venue_id, event_name) where event_name = 'day_overview'
        do update
        set ts_created = now() at time zone 'utc',
            ts_updated = now() at time zone 'utc';

end
$$
language PLPGSQL;

-- Get booking organisation ID
CREATE OR REPLACE FUNCTION get_booking_organisation_id(_booking_id integer)
  RETURNS integer AS
$func$
BEGIN
   RETURN (
        select		o.organisation_id
        from        organisation o
        join        venue v on o.organisation_id = v.organisation_id
        join        "space" s on v.venue_id = s.venue_id
        join        booking b on s.space_id = b.space_id
        where       b.booking_id = _booking_id
        union
        select		o2.organisation_id
        from        organisation o2
        join   		venue v2 on o2.organisation_id = v2.organisation_id
        join   		booking b2 on b2.venue_id = v2.venue_id
        where       b2.booking_id = _booking_id
    );
END
$func$  LANGUAGE plpgsql;

-- Get space organisation ID
CREATE OR REPLACE FUNCTION get_space_organisation_id(_space_id integer)
  RETURNS integer AS
$func$
BEGIN
   RETURN (
        select		o.organisation_id
        from        organisation o
        join   		venue v on o.organisation_id = v.organisation_id
        join   		"space" s on s.venue_id = v.venue_id
        where       s.space_id = _space_id
    );
END
$func$  LANGUAGE plpgsql;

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

create or replace function generate_invoice_id ()
    returns trigger as $$
declare
    _year smallint;
    _month smallint;
    _number int;
begin
    -- get the current year
    select extract(year from now() at time zone 'utc') into _year;

    -- get the current month
    select extract(month from now() at time zone 'utc') into _month;

    -- define the next sequence value for invoice number
    select  coalesce(
        (
            select  max(invoice_number)
            from    invoice
            where   invoice_year = _year
            and     invoice_month = _month
        )::int
        ,   0
    ) + 1 into _number;

    -- set the year, month and number to the NEW record
    NEW.invoice_year = _year;
    NEW.invoice_month = _month;
    NEW.invoice_number = _number;

    -- build the NEW record invoice_id by concatenating the values above
    NEW.invoice_id = _year::text || '-' || _month || '/' || _number;
    return NEW;
end;
$$
language 'plpgsql';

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

create or replace function first_venue_action_card()
returns trigger as $$
declare
    is_first_venue boolean;
begin
    -- check if organisation has no venues created
    select count(venue_id) = 0
    into   is_first_venue
    from   venue v
    where  v.organisation_id = NEW.organisation_id;

    -- if true then insert an action card record for a vendor
    if found and is_first_venue is true then
        insert into event_notification(account_id, organisation_id, event_name, event_type, event_status)
        values (
            NEW.account_id
        ,   NEW.organisation_id
        ,   'first_venue_created'::eventnames
        ,   'ACTION'::eventtypes
        ,   'ACTIVE'::eventstatuses
        )
        on conflict do nothing;
    end if;

    return null;
end
$$
language PLPGSQL;

create or replace function first_venue_created()
returns trigger as $$
declare
    is_first_venue boolean;
begin
    select count(*) = 1
    into   is_first_venue
    from   venue v
    where  v.organisation_id = NEW.organisation_id;

    if found then
        -- Change ACTIVE Action to PERFORMED for Vendor
        update  event_notification
        set     event_status = 'PERFORMED'
        ,       is_deleted = true
        ,       ts_updated = now() at time zone 'utc'
        where   organisation_id = NEW.organisation_id
        and     event_name = 'first_venue_created'::eventnames;

        -- insert new `event_notification` notification record
        insert into event_notification(account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status)
        values (
            (select account_id from account_organisation_role where organisation_id = NEW.organisation_id limit 1)
        ,   NEW.venue_id
        ,   null
        ,   NEW.organisation_id
        ,   null
        ,   'first_space_created'::eventnames
        ,   'ACTION'::eventtypes
        ,   'ACTIVE'::eventstatuses
        )
        on conflict do nothing;

        return null;
    end if;
end
$$
language PLPGSQL;

-- First Venue created + Payout details action card
create or replace function payout_details_action_card()
returns trigger as $$
declare
    is_first_space boolean;
    has_no_bank_ascription boolean;
    _vendor_id int;
    _organisation_id int;
begin
    --  Define if the created space is first
    select count(*) = 1
    into   is_first_space
    from   space s
    join   venue v on s.venue_id = v.venue_id
    where  v.venue_id = NEW.venue_id;

    --  Define if the organisation has bank ascription records
    select  count(*) = 0
    into    has_no_bank_ascription
    from    organisation_bank ob
    where   ob.organisation_id = (
                select  o.organisation_id
                from    "space" s
                join    venue v on v.venue_id = s.venue_id
                join    organisation o on o.organisation_id = v.organisation_id
                where   s.space_id = NEW.space_id
            );

    --  Define vendor and organisation ID
    select  a.account_id, o.organisation_id
    into    _vendor_id, _organisation_id
    from    account a
    join    account_organisation_role aor on a.account_id = aor.account_id
    join    "role" r on aor.role_id = r.role_id
    join    organisation o on aor.organisation_id = o.organisation_id
    join    venue v on o.organisation_id = v.organisation_id
    join    "space" s on v.venue_id = s.venue_id
    where   s.space_id = NEW.space_id
    and     r.role_type = 'OWNER'::roletype;

    if found and is_first_space is true then
        -- Change ACTIVE action to PERFORMED for vendor
        update  event_notification
        set     event_status = 'PERFORMED'
        ,       is_deleted = true
        ,       ts_updated = now() at time zone 'utc'
        where   venue_id = NEW.venue_id
        and     event_name = 'first_space_created'::eventnames;
    end if;

    if has_no_bank_ascription and is_first_space and _vendor_id is not null and _organisation_id is not null then
        -- insert new `event_notification` record for a vendor
        insert into event_notification(account_id, venue_id, space_id, organisation_id, event_name, event_type, event_status)
        values (
            _vendor_id
        ,   NEW.venue_id
        ,   NEW.space_id
        ,   _organisation_id
        ,   'payout_details_submitted'::eventnames
        ,   'ACTION'::eventtypes
        ,   'ACTIVE'::eventstatuses
        );
    end if;

    return null;
end
$$
language PLPGSQL;

create or replace function payout_details_submitted()
returns trigger as $$
declare
    is_payout_details_submitted boolean;

begin
--  set is_payout_details_submitted
    select count(*) = 1
    into   is_payout_details_submitted
    from   organisation_bank ob
    where  ob.organisation_id = NEW.organisation_id;
    if found then
        -- Change ACTIVE Action to PERFORMED for Vendor
        update  event_notification
        set     event_status = 'PERFORMED'
        ,       is_deleted = true
        ,       ts_updated = now() at time zone 'utc'
        where   organisation_id = NEW.organisation_id
        and     event_name = 'payout_details_submitted'::eventnames;

        return null;
    end if;
end
$$
language PLPGSQL;

create or replace function space_activated_action_card()
returns trigger as $$
begin
    -- insert new `event_notification` notification record
    insert into event_notification(account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status)
    values (
        (select aor.account_id
         from space s
         join venue v on s.venue_id = v.venue_id
         join account_organisation_role aor on aor.organisation_id = v.organisation_id
         where s.space_id = NEW.space_id
         limit 1)
    ,   NEW.venue_id
    ,   NEW.space_id
    ,   (select aor.organisation_id
         from space s
         join venue v on s.venue_id = v.venue_id
         join account_organisation_role aor on aor.organisation_id = v.organisation_id
         where s.space_id = NEW.space_id
         limit 1)
    ,   null
    ,   'space_activated'::eventnames
    ,   'ACTION'::eventtypes
    ,   'ACTIVE'::eventstatuses
    )
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create or replace function space_activated()
returns trigger as $$
declare
    _seo_city_id int;
    _seo_region_id int;
begin
    -- Change ACTIVE Action to PERFORMED for Vendor
    update  event_notification
    set     event_status = 'PERFORMED'::eventstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    where   space_id = NEW.space_id
    and     event_name = 'space_activated'::eventnames;

    -- increment SEO counters for related city and region

    -- get SEO city and region IDs
    select	sc.seo_city_id, sr.seo_region_id
    into    _seo_city_id, _seo_region_id
    from	"space" s
    join	venue v on v.venue_id = s.venue_id
    join	geo g on g.geo_id = v.geo_id
    join	seo_city sc on sc.seo_city_id = g.seo_city_id
    join    seo_region sr on sc.seo_region_id = sr.seo_region_id
    where	s.space_id = NEW.space_id;

    with _active_spaces_in_city as (
        select	count(1) as counter
        from	"space" s
        join	venue v on v.venue_id = s.venue_id
        join	geo g on g.geo_id = v.geo_id
        join	seo_city sc on sc.seo_city_id = g.seo_city_id
        where	s.is_active is true
        and		sc.seo_city_id = _seo_city_id
    ),
    _active_spaces_in_region as (
        select	count(1) as counter
        from	"space" s
        join	venue v on v.venue_id = s.venue_id
        join	geo g on g.geo_id = v.geo_id
        join	seo_city sc on sc.seo_city_id = g.seo_city_id
        join    seo_region sr on sc.seo_region_id = sr.seo_region_id
        where	s.is_active is true
        and		sr.seo_region_id = _seo_region_id
    ),
    -- update SEO city counter
    _updated_seo_city_counter as (
        update  seo_city sc
        set     counter = s.counter
        ,       ts_updated = now()
        from    _active_spaces_in_city s
        where	sc.seo_city_id = _seo_city_id
    )
    -- update SEO region counter
    update  seo_region sr
    set     counter = s.counter
    ,       ts_updated = now()
    from    _active_spaces_in_region s
    where	sr.seo_region_id = _seo_region_id;

    return null;
end
$$
language PLPGSQL;

create or replace function unique_booking_hash ()
    returns trigger
    as $$
    -- Declare the variables we'll be using.
declare
    key TEXT;
    qry TEXT;
    found TEXT;
begin
    -- generate the first part of a query as a string with safely
    -- escaped table name, using || to concat the parts
    qry := 'SELECT booking_hash FROM ' || quote_ident(TG_TABLE_NAME) || ' WHERE booking_hash=';
    -- This loop will probably only run once per call until we've generated
    -- millions of ids.
    loop
        -- Generate our string bytes and re-encode as a base64 string.
        key := encode(gen_random_bytes(6), 'base64');
        -- Base64 encoding contains 2 URL unsafe characters by default.
        -- The URL-safe version has these replacements.
        key := replace(key, '/', random_char ());
        -- url safe replacement
        key := replace(key, '+', random_char ());
        -- url safe replacement
        -- Concat the generated key (safely quoted) with the generated query
        -- and run it.
        -- SELECT booking_hash FROM "booking" WHERE booking_hash='blahblah' INTO found
        -- Now "found" will be the duplicated id or NULL.
        execute qry || quote_literal(key) into found;
        -- Check to see if found is NULL.
        -- If we checked to see if found = NULL it would always be FALSE
        -- because (NULL = NULL) is always FALSE.
        if length(key) = 8 and found is null then
            -- If we didn't find a collision then leave the LOOP.
            EXIT;
        end if;
        -- We haven't EXITed yet, so return to the top of the LOOP
        -- and try again.
    end loop;
    -- NEW and OLD are available in TRIGGER PROCEDURES.
    -- NEW is the mutated row that will actually be INSERTed.
    -- We're replacing id, regardless of what it was before
    -- with our key variable.
    NEW.booking_hash = key;
    -- The RECORD returned here is what will actually be INSERTed,
    -- or what the next trigger will get if there is one.
    return NEW;
end;
$$
language 'plpgsql';

-- Activate venue if one of the child spaces becomes active
create or replace function activate_venue_label()
    returns trigger
    as $$
begin
    update  venue v
    set     is_active = true
    ,       ts_updated = now()
    where   v.venue_id = (select venue_id from "space" where space_id = NEW.space_id)::int;

    return null;
end
$$
language PLPGSQL;

-- Deactivate venue is all child spaces become inactive
create or replace function deactivate_venue_label()
    returns trigger
    as $$
declare
    _has_active_spaces bool;
    _seo_city_id int;
    _seo_region_id int;
begin
    -- check the venue has at least one active space
    select  count(1)::int::bool
    into    _has_active_spaces
    from    "space" s
    where   s.venue_id = NEW.venue_id
    and     s.is_active is true;

    -- if venue has no active spaces - deactivate venue label
    update  venue v
    set     is_active = false
    ,       ts_updated = now()
    where   v.venue_id = NEW.venue_id
    and     not _has_active_spaces;

    -- decrement SEO counters for related city and region

    -- get SEO city and region IDs
    select	sc.seo_city_id, sr.seo_region_id
    into    _seo_city_id, _seo_region_id
    from	"space" s
    join	venue v on v.venue_id = s.venue_id
    join	geo g on g.geo_id = v.geo_id
    join	seo_city sc on sc.seo_city_id = g.seo_city_id
    join    seo_region sr on sc.seo_region_id = sr.seo_region_id
    where	s.space_id = NEW.space_id;

    with _active_spaces_in_city as (
        select	count(1) as counter
        from	"space" s
        join	venue v on v.venue_id = s.venue_id
        join	geo g on g.geo_id = v.geo_id
        join	seo_city sc on sc.seo_city_id = g.seo_city_id
        where	s.is_active is true
        and		sc.seo_city_id = _seo_city_id
    ),
    _active_spaces_in_region as (
        select	count(1) as counter
        from	"space" s
        join	venue v on v.venue_id = s.venue_id
        join	geo g on g.geo_id = v.geo_id
        join	seo_city sc on sc.seo_city_id = g.seo_city_id
        join    seo_region sr on sc.seo_region_id = sr.seo_region_id
        where	s.is_active is true
        and		sr.seo_region_id = _seo_region_id
    ),
    -- update SEO city counter
    _updated_seo_city_counter as (
        update  seo_city sc
        set     counter = s.counter
        ,       ts_updated = now()
        from    _active_spaces_in_city s
        where   sc.seo_city_id = _seo_city_id
    )
    -- update SEO region counter
    update  seo_region sr
    set     counter = s.counter
    ,       ts_updated = now()
    from    _active_spaces_in_region s
    where   sr.seo_region_id = _seo_region_id;

    return null;
end
$$
language PLPGSQL;

create or replace function notify_admin_changed()
    returns trigger as $$
declare
    event_name varchar;
    payload json;
begin
    -- define the event name
    select  case
            when NEW.is_admin is true then 'admin_added'
            when NEW.is_admin is false then 'admin_removed'
            end
    into    event_name;

    -- get notification payload
    select json_build_object(
        'chat_user_id', a.chat_user_id,
        'account_id', a.account_id,
        'first_name', a.first_name,
        'last_name', a.last_name,
        'avatar_link', i.image_meta -> 'url',
        'support_chat_ids', array_remove(array_agg(c), null)
    )
    into    payload
    from	account a
    left join image i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
    left join lateral (
        select channel_id
        from chat
        where chat_type = 'SUPPORT'::chattypes
    ) c on true
    where   a.account_id = NEW.account_id
    group by a.chat_user_id, a.account_id, a.first_name, a.last_name, i.image_meta
    limit 1;

    if event_name is not null then
        perform pg_notify(event_name::text, payload::text);
    end if;
    return NEW;
end;
$$
language 'plpgsql';

create or replace function insert_calendar_event_uid()
    returns trigger
    language plpgsql
    as $$
begin
    NEW.calendar_event_uid := NEW.space_availability_id;
    return NEW;
end
$$;

-- function takes an account ID, generates the email token and sends the pg_notify signal
create or replace function generate_email_token_and_notify(account_id int)
    returns varchar
    as $$
declare
    generated_email_token varchar;
    payload json;
begin
    -- generate email auth token
    -- the token is a first 9 characters of a sha512 hexdigest of account ID with the current unix timestamp
    select left(
        encode(
            sha512(concat(account_id::varchar, extract(epoch from now())::varchar)::bytea), 'hex'
        )::varchar, 9
    ) into generated_email_token;

    -- build a payload for the postgres listener
    select      json_build_object(
                    'email_token', generated_email_token
                ,   'account_id', account_id
                )
    into        payload;

    -- issue pg_notify signal
    if payload is not null then
        perform pg_notify('email_token_generated', payload::text);
    end if;

    return generated_email_token;
end;
$$
language plpgsql;

-- trigger procedure to insert new seo records when new geo places are added
create or replace function insert_seo_record()
    returns trigger as $$
declare
    _seo_city_id int4;
begin
    -- check if the region is new
    perform 1
    from    geo
    where   region = NEW.region;

    if not found then
        insert into seo_region(
            seo_region_name, seo_region_slug, counter, label_id, latitude, longitude, geom
        )
        select  jsonb_build_object('nl', NEW.region, 'en', NEW.region)
        ,       concat('/', slugify(NEW.region))
        ,       0
        ,       1
        ,       NEW.latitude
        ,       NEW.longitude
        ,       NEW.geom
        on conflict do nothing;
    end if;

    -- check if the city is new
    perform 1
    from    geo
    where   city = NEW.city
    and     region = NEW.region;

    if not found then
        with inserted_seo_city as (
            insert into seo_city(
                seo_region_id, seo_city_name, seo_city_slug, counter, label_id, latitude, longitude, geom,
                seo_city_description, seo_city_secondary_description_title, seo_city_secondary_description
            )
            select  sr.seo_region_id
            ,       jsonb_build_object('nl', NEW.city, 'en', NEW.city)
            ,       concat('/', slugify(NEW.region), '/', slugify(NEW.city))
            ,       0
            ,       1
            ,       NEW.latitude
            ,       NEW.longitude
            ,       NEW.geom
            ,       jsonb_build_object('nl', null, 'en', null)
            ,       jsonb_build_object('nl', null, 'en', null)
            ,       jsonb_build_object('nl', null, 'en', null)
            from    seo_region sr
            where   sr.seo_region_slug = concat('/', slugify(NEW.region))
            on conflict (seo_city_slug) do update set ts_updated = now()
            returning *
        )
        select seo_city_id from inserted_seo_city into _seo_city_id;
    else
        select  sc.seo_city_id
        into    _seo_city_id
        from    seo_city sc
        join    seo_region sr on sc.seo_region_id = sr.seo_region_id
        where   sc.seo_city_name ->> 'en' = NEW.city
        and     sr.seo_region_name ->> 'en' = NEW.region
        limit   1;
    end if;

    NEW.seo_city_id = _seo_city_id;

    return NEW;
end;
$$
language PLPGSQL;

create or replace function set_collection_slug()
    returns trigger
    language plpgsql
    as $$
declare
    key text;
    qry text;
    found text;
begin
    -- generate the first part of a query as a string with safely
    -- escaped table name, using || to concat the parts
    qry := 'SELECT collection_hash FROM ' || quote_ident(TG_TABLE_NAME) || ' WHERE collection_hash=';
    -- This loop will probably only run once per call until we've generated
    -- millions of ids.
    loop
        -- Generate our string bytes and re-encode as a base64 string.
        key := encode(gen_random_bytes(6), 'base64');
        -- Base64 encoding contains 2 URL unsafe characters by default.
        -- The URL-safe version has these replacements.
        key := replace(key, '/', random_char ());
        -- url safe replacement
        key := replace(key, '+', random_char ());
        -- url safe replacement
        -- Concat the generated key (safely quoted) with the generated query
        -- and run it.
        -- SELECT venue_hash FROM "venue" WHERE venue_hash='blahblah' INTO found
        -- Now "found" will be the duplicated id or NULL.
        execute qry || quote_literal(key) into found;
        -- Check to see if found is NULL.
        -- If we checked to see if found = NULL it would always be FALSE
        -- because (NULL = NULL) is always FALSE.
        if length(key) = 8 and found is null then
            -- If we didn't find a collision then leave the LOOP.
            EXIT;
        end if;
        -- We haven't EXITed yet, so return to the top of the LOOP
        -- and try again.
    end loop;
    -- NEW and OLD are available in TRIGGER PROCEDURES.
    -- NEW is the mutated row that will actually be INSERTed.
    -- We're replacing id, regardless of what it was before
    -- with our key variable.
    NEW.collection_hash = key;
    -- The RECORD returned here is what will actually be INSERTed,
    -- or what the next trigger will get if there is one.

    NEW.slug := concat('/', key, '/', slugify(NEW.collection_name));
    return NEW;
end
$$;

create or replace function send_calendar_event_removed_callback()
returns trigger as $$
declare
    calendar_payload json;
begin
    -- generate payload for calendar event listener which deletes the expired calendar event
    select 	    array_to_json(
                    coalesce(
                        array_agg(
                            json_build_object(
                                'calendar_id', sc.calendar_id,
                                'access_token', sca.access_token,
                                'refresh_token', sca.refresh_token,
                                'expires_in', sca.token_expiration,
                                'booking_hash', b.booking_hash
                            )
                        )
                    ,	'{}'
                    )
                )::jsonb as synchronized_calendars
    into        calendar_payload
    from        space_calendar sc
    join        space_calendar_access sca on sc.space_calendar_access_id = sca.space_calendar_access_id
    join        "space" s on sca.space_id = s.space_id
    join        booking b on s.space_id = b.space_id
    join        "order" o on b.booking_id = o.booking_id
    join        account a on sca.account_id = a.account_id
    where       sc.is_deleted is false
    and         sc.is_synchronized is true
    and         o.booking_id = NEW.booking_id;

    -- send notify signal for calendar event handler
    if calendar_payload is not null then
        perform pg_notify('booking_expired', calendar_payload::text);
    end if;

    return null;
end
$$
language PLPGSQL;

create or replace function send_calendar_event_status_changed_callback()
returns trigger as $$
declare
    calendar_payload json;
begin
    -- generate payload for calendar event listener which updates the calendar event status
    select 	    array_to_json(
                    coalesce(
                        array_agg(
                            json_build_object(
                                'calendar_id', sc.calendar_id,
                                'access_token', sca.access_token,
                                'refresh_token', sca.refresh_token,
                                'expires_in', sca.token_expiration,
                                'booking_hash', b.booking_hash,
                                'booking_status', b.booking_status,
                                'meeting_name', b.meeting_name,
                                'account_locale', a.locale
                            )
                        )
                    ,	'{}'
                    )
                )::jsonb as synchronized_calendars
    into        calendar_payload
    from        space_calendar sc
    join        space_calendar_access sca on sc.space_calendar_access_id = sca.space_calendar_access_id
    join        "space" s on sca.space_id = s.space_id
    join        booking b on s.space_id = b.space_id
    join        account a on sca.account_id = a.account_id
    join        "order" o on o.booking_id = b.booking_id
    where       sc.is_deleted is false
    and         sc.is_synchronized is true
    and         o.booking_id = NEW.booking_id;

    -- send notify signal for calendar event handler
    if calendar_payload is not null then
        perform pg_notify('order_paid', calendar_payload::text);
    end if;

    return null;
end
$$
language PLPGSQL;

create or replace function increment_coupon_usage()
    returns trigger
    language plpgsql
    as $$
begin
    update  coupon c
    set     times_used = NEW.times_used
    where   c.coupon_id = NEW.coupon_id;

    return NEW;
end
$$;

create or replace function send_booking_status_updated_analytics()
returns trigger as $$
declare
    _timezone text;
begin
    select get_timezone() into _timezone;

    -- the payload
    perform     pg_notify(
                    'booking_status_updated'::text
                ,   json_build_object(
                        'booking_id', b.booking_id
                    ,   'booking_type', b.booking_type
                    ,   'booking_status', b.booking_status
                    ,   'booker_name', concat(booker.first_name, ' ', booker.last_name)
                    ,   'booker_email', booker.email
                    ,   'booker_phone', booker.phone
                    ,   'booking_start', to_char(b.booking_start at time zone _timezone, 'HH24:MI')
                    ,   'booking_end', to_char(b.booking_end at time zone _timezone, 'HH24:MI')
                    ,   'booking_date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY')
                    ,   'space_name', s.internal_name
                    ,   'venue_name', v.venue_name
                    ,   'organisation_name', org.organisation_name
                    ,   'space_image_url', i.image_meta -> 'url'
                    ,   'order_total', o.order_total
                    ,   'order_state', o.order_state
                    ,   'vendor_name', concat(vendor.first_name, ' ', vendor.last_name)
                    ,   'vendor_email', vendor.email
                    ,   'vendor_phone', vendor.phone
                    ,   'cancellation_reason', b.cancellation_reason
                    ,   'is_afterpay', b.is_afterpay_requested
                    ,   'coupon_code', b.booking_meta -> 'coupon' ->> 'coupon_code'
                    )::text
                )
    from        booking b
    join        "order" o on o.booking_id = b.booking_id
    join        rel_booking_account rba on b.booking_id = rba.booking_id
                and rba.relation_type = 'booker'::bookingaccountrelationtypes
    join        account booker on booker.account_id = rba.account_id
    join        "space" s on b.space_id = s.space_id
    left join lateral (
                select  i.image_meta
                from    image i
                where   i.entity_type = 'SPACE'::imageentitytypes
                and     i.entity_id = s.space_id
                and     i."order" = 0
                limit   1
                ) i on true
    join        venue v on v.venue_id = s.venue_id
    join        organisation org on v.organisation_id = org.organisation_id
    join        account_organisation_role aor on aor.organisation_id = org.organisation_id
    join        account vendor on vendor.account_id = aor.account_id
                and aor.role_id = 1
    where       b.booking_id = NEW.booking_id
    group by    b.booking_id, b.booking_type, b.booking_status, booker.first_name, booker.last_name, booker.email,
                booker.phone, b.booking_start, b.booking_end, s.internal_name, s.space_name, v.venue_name,
                o.order_total, i.image_meta, vendor.first_name, vendor.last_name, vendor.email,
                vendor.phone, org.organisation_name, o.order_state, b.cancellation_reason;

    return null;
end
$$
language PLPGSQL;

-- When the new space is activated by the vendor, this action card reminds they need to sync the agenda with the
-- external calendar;
-- or when the existing calendar synchronization gets removed
-- Action card is issued only for the organisation owner
create or replace function agenda_sync_action_card()
returns trigger as $$
begin
    -- insert new `event_notification` record for a vendor
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, event_name, event_type, event_status
    )
    select  a.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       o.organisation_id
    ,       'space_agenda_is_not_synchronized'::eventnames
    ,       'ACTION'::eventtypes
    ,       'ACTIVE'::eventstatuses
    from    account a
    join    account_organisation_role aor on a.account_id = aor.account_id
    join    organisation o on aor.organisation_id = o.organisation_id
    join    venue v on o.organisation_id = v.organisation_id
    join    "space" s on v.venue_id = s.venue_id
    join    "role" r on aor.role_id = r.role_id
    where   s.space_id = NEW.space_id
    and     r.role_type = 'OWNER'::roletype
    and     not coalesce(
                (select true from space_calendar sc where sc.space_id = s.space_id and sc.is_synchronized is true),
                false
            )
    and     not exists (
                select  1
                from    event_notification en
                where   en.space_id = s.space_id
                and     en.organisation_id = o.organisation_id
                and     en.account_id = a.account_id
                and     en.event_name = 'space_agenda_is_not_synchronized'::eventnames
            );

    if not found then
        -- update existing `event_notification` record for a vendor
        update  event_notification en
        set     event_status = 'ACTIVE'::eventstatuses
        ,       is_deleted = false
        ,       is_read = false
        from    "space" s
        left join space_calendar sc on s.space_id = sc.space_id
        where   en.space_id = s.space_id and s.space_id = NEW.space_id
        and     SC.is_synchronized is false
        and     event_name = 'space_agenda_is_not_synchronized'::eventnames;
    end if;

    return null;
end
$$
language PLPGSQL;

-- When the space agenda is synchronized with the external calendar, the respective action card goes performed
create or replace function deactivate_space_agenda_sync_reminder()
returns trigger as $$
begin
    update  event_notification en
    set     event_status = 'PERFORMED'::eventstatuses
    ,       is_deleted = true
    ,       is_read = true
    ,       ts_updated = now()
    where   en.space_id = NEW.space_id
    and     en.event_name = 'space_agenda_is_not_synchronized'::eventnames
    and     en.event_type = 'ACTION'::eventtypes
    and     en.event_status = 'ACTIVE'::eventstatuses;

    return null;
end
$$
language PLPGSQL;

create or replace function send_reservation_is_expiring_email(_booking_id int4)
returns void as $$
declare
    _timezone text;
begin
    select get_timezone() into _timezone;

    -- insert task_queue for the guest user (booker)
    insert into task_queue(event_name, payload)
    select      'booking_reservation_is_expiring'
    ,           jsonb_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'phone', a.phone
                ,   'reservation_deadline', to_char(
                        b.ts_reservation_end at time zone _timezone
                    ,   'DD-MM-YYYY HH24:MI'
                    )
                ,   'booking_id', b.booking_id
                ,	'booking_date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY HH24:MI')
                ,	'space_name', s.internal_name
                ,	'venue_name', v.venue_name
                ,   'email_token', generate_email_token_and_notify(a.account_id)
                ,   'utm_tags', json_build_object(
                        'utm_campaign', 'booking_reservation_reminder',
                        'utm_id', 'booking_reservation_reminder',
                        'utm_medium', 'email',
                        'utm_source', rba.relation_type
                    )
                )
    from        booking b
    join        "space" s on b.space_id = s.space_id
    join        venue v on s.venue_id = v.venue_id
    join        rel_booking_account rba on b.booking_id = rba.booking_id
    and         rba.relation_type = 'booker'::bookingaccountrelationtypes
    join        account a on a.account_id = rba.account_id  -- recipient is booker
    where       b.booking_id = _booking_id
    group by	a.locale, a.first_name, a.email, a.phone, b.ts_reservation_end, b.booking_id,
                b.booking_start, s.internal_name, v.venue_name, a.account_id, rba.relation_type
    on conflict do nothing;
end
$$
language PLPGSQL;

create or replace function encode_uri(input_string text)
  returns text
as $$
  import urllib.parse
  return urllib.parse.quote_plus(input_string, safe='~@#$&()*!+=:;,.?/\\''')
$$ language plpython3u immutable strict;

create or replace function decrease_organisation_rating()
returns trigger as $$
begin
    update  organisation_reliability_rating orr
    set     score = case when orr.score > 0 then orr.score - 2 else orr.score end
    ,       ts_updated = now()
    from    organisation o
    join    booking b on o.organisation_id = b.organisation_id
    where   o.organisation_id = b.organisation_id
    and     o.organisation_id = orr.organisation_id
    and     b.booking_id = NEW.booking_id;

    return null;
end
$$
language PLPGSQL;

create or replace function increase_organisation_rating()
returns trigger as $$
begin
    update  organisation_reliability_rating orr
    set     score = case when orr.score < 10 then orr.score + 2 else orr.score end
    ,       ts_updated = now()
    from    organisation o
    join    booking b on o.organisation_id = b.organisation_id
    where   o.organisation_id = b.organisation_id
    and     o.organisation_id = orr.organisation_id
    and     b.booking_id = NEW.booking_id;

    return null;
end
$$
language PLPGSQL;

create or replace function notify_user_notifications_counter_changed()
returns trigger as $$
declare notifications_count int;
begin
    select  count(en.event_notification_id)
    into    notifications_count
    from    event_notification en
    join    account a on en.account_id = a.account_id
    where   en.is_read = false
    and     en.is_deleted = false
    and     en.account_id = NEW.account_id;

    perform     pg_notify(
                    'user_notifications_counter_changed'::text
                ,   json_build_object(
                        'account_id', NEW.account_id
                    ,   'counter', coalesce(notifications_count, 0)
                    )::text
                );
    return null;
end
$$
language PLPGSQL;

create or replace function get_original_booking_id(_booking_id int)
returns int as $$
declare
    original_booking_id int;
begin
    with recursive booking_hierarchy as (
        select  b.booking_id
        ,       b.origin_id
        from    booking b
        where   b.booking_id = _booking_id
        union all
        select  b.booking_id
        ,       b.origin_id
        from    booking b
        inner join booking_hierarchy bh on b.booking_id = bh.origin_id
    )
    select  bh.booking_id
    into    original_booking_id
    from    booking_hierarchy bh
    where   bh.origin_id is null -- Select only the rows where origin_id is NULL, indicating the original booking
    and     bh.booking_id <> _booking_id
    order by bh.booking_id
    limit   1;

    return original_booking_id;
end;
$$
language plpgsql;

create or replace function get_replacement_booking_id(_booking_id int)
returns int as $$
declare
    replacement_booking_id int;
begin
    with recursive booking_hierarchy as (
        select  b.booking_id
        ,       b.origin_id
        from    booking b
        where   b.booking_id = _booking_id
        union all
        select  b.booking_id
        ,       b.origin_id
        from    booking b
        inner join booking_hierarchy bh on b.origin_id = bh.booking_id
    )
    select  bh.booking_id
    into    replacement_booking_id
    from    booking_hierarchy bh
    where   bh.booking_id <> _booking_id
    order by bh.booking_id desc
    limit   1;

    return replacement_booking_id;
end;
$$
language plpgsql;

create or replace function remove_space_notifications()
returns trigger as $$
begin
    -- mark all space notifications and action cards as read and deleted
    update  event_notification en
    set     is_deleted = true
    ,       event_status = 'EXPIRED'::eventstatuses
    ,       ts_updated = now()
    where   en.space_id = OLD.space_id;

    return null;
end
$$
language PLPGSQL;

create or replace function remove_venue_notifications()
returns trigger as $$
begin
    -- mark all venue notifications and action cards as read and deleted
    update  event_notification en
    set     is_deleted = true
    ,       event_status = 'EXPIRED'::eventstatuses
    ,       ts_updated = now()
    where   en.venue_id = OLD.venue_id;

    return null;
end
$$
language PLPGSQL;

create or replace function remove_booking_notifications()
returns trigger as $$
begin
    -- mark all booking notifications and action cards as read and deleted
    update  event_notification en
    set     is_deleted = true
    ,       event_status = 'EXPIRED'::eventstatuses
    ,       ts_updated = now()
    where   en.booking_id = OLD.booking_id
    and     NEW.is_deleted = true;

    return null;
end
$$
language PLPGSQL;

create or replace function update_space_guests_columns()
returns trigger as $$
declare
    space_min_guests int4;
    space_max_guests int4;
    _space_id int4;
begin
    select      min(sc.min_guests), max(sc.max_guests), sc.space_id
    into        space_min_guests, space_max_guests, _space_id
    from        space_configuration sc
    where       case when (TG_OP = 'DELETE') then sc.space_id = OLD.space_id else sc.space_id = NEW.space_id end
    group by    sc.space_id;

    update  "space" s
    set     min_guests = coalesce(space_min_guests, 0)
    ,       max_guests = coalesce(space_max_guests, 0)
    ,       ts_updated = now()
    where   s.space_id = _space_id;

    return null;
end
$$
language PLPGSQL;

create or replace function update_coupon_times_applied_column()
returns trigger as $$
begin
    update  coupon c
    set     times_applied = c.times_applied - 1
    ,       ts_updated = now()
    where   c.coupon_id = OLD.coupon_id;

    return null;
end
$$
language PLPGSQL;

create or replace function restore_discount_coupon()
    returns trigger
    language plpgsql
    as $$
declare
    _coupon_id integer;
begin
    select  b.booking_meta -> 'coupon' ->> 'coupon_id'
    into    _coupon_id
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    where   o.order_id = NEW.order_id;

    if _coupon_id is not null then
        delete
        from    rel_account_coupon rac
        where   rac.coupon_id = _coupon_id::int
        and     rac.is_used = false
        and     rac.account_id in (
                    select  a.account_id
                    from    account a
                    join    rel_booking_account rba on a.account_id = rba.account_id
                    join    booking b on rba.booking_id = b.booking_id
                    join    "order" o on b.booking_id = o.booking_id
                    where   o.order_id = NEW.order_id
                );
    end if;

    return NEW;
end
$$;

create or replace function get_timezone()
returns text as $$
begin
    return 'Europe/Amsterdam'::text;
end
$$
language PLPGSQL;

create or replace function check_event_notification_can_be_inserted()
returns trigger as $$
begin
    if new.event_name in (
        select  e.event_name
        from    "event" e
        join    rel_account_event rae on rae.event_id = e.event_id and rae.account_id = new.account_id
        where   rae.is_enabled = false
    ) then
        return null; -- user unsubscribed from receiving this type of events, skip record insertion
    else
        return new;
    end if;
end;
$$ language plpgsql;

create or replace function check_task_queue_can_be_inserted()
returns trigger as $$
begin
    if new.event_name in (
        select  e.event_name::varchar
        from    "event" e
        join    account a on a.email = new.payload::json ->> 'email'::varchar
        join    rel_account_event rae on rae.event_id = e.event_id and rae.account_id = a.account_id
        where   rae.is_enabled = false
    ) then
        return null; -- user unsubscribed from receiving this type of events, skip record insertion
    else
        return new;
    end if;
end;
$$ language plpgsql;

-- migrate:down

drop function if exists check_task_queue_can_be_inserted;

drop function check_event_notification_can_be_inserted;

drop function if exists get_timezone;

drop function restore_discount_coupon;

drop function update_coupon_times_applied_column;

drop function update_space_guests_columns;

drop function remove_booking_notifications;

drop function remove_venue_notifications;

drop function remove_space_notifications;

drop function get_replacement_booking_id;

drop function get_original_booking_id;

drop function notify_user_notifications_counter_changed;

drop function increase_organisation_rating;

drop function decrease_organisation_rating;

drop function encode_uri;

drop function send_reservation_is_expiring_email;

drop function deactivate_space_agenda_sync_reminder;

drop function agenda_sync_action_card;

drop function send_booking_status_updated_analytics;

drop function increment_coupon_usage;

drop function send_calendar_event_status_changed_callback;

drop function send_calendar_event_removed_callback;

drop function set_collection_slug;

drop function insert_seo_record;

drop function generate_email_token_and_notify;

drop function insert_calendar_event_uid;

drop function notify_admin_changed;

drop function deactivate_venue_label;

drop function activate_venue_label;

drop function unique_booking_hash;

drop function space_activated;

drop function space_activated_action_card;

drop function payout_details_submitted;

drop function payout_details_action_card;

drop function first_venue_created;

drop function first_venue_action_card;

drop function check_pending_payout_failure_reports;

drop function check_pending_credit_note_reports;

drop function generate_invoice_id;

drop function config (variadic path_array text[]);

drop function config;

drop function unique_venue_hash;

drop function unique_channel_id;

drop function random_char;

drop function slugify;

drop function set_venue_slug;

drop function update_venue_slug;

drop function update_child_spaces_names;

drop function update_venue_url;

drop function update_child_spaces_urls;

drop function update_ts_customer_approval_dl;

drop function booking_check_for_reservation_dl;

drop function booking_check_event_passed;

drop function order_check_for_host_approval_dl;

drop function order_check_for_customer_approval_dl;

drop function order_check_for_offer_validity_dl;

drop function set_unique_default_space_configuration;

drop function change_venue_label_status;

drop function check_if_venue_exists;

drop function check_if_space_exists;

drop function notify_day_overview;

drop function check_for_payouts;

drop type eventnames;
