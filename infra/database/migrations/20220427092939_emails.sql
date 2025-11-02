-- migrate:up
set search_path to asq,public;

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

create or replace function send_order_paid_emails()
returns trigger as $$
declare
    is_booking_free boolean;
    _timezone text;
begin
    select get_timezone() into _timezone;

    -- define if booking has 100% discount coupon applied
    select      case when (b.booking_meta -> 'coupon' ->> 'discount_percentage')::int = 100 and o.order_total = 0
                then true else false end
    into        is_booking_free
    from        booking b
    join        "order" o on b.booking_id = o.booking_id
    where       b.booking_id = NEW.booking_id;

    -- Send booking confirmation email to the booker (and payer if exists)
    -- The confirmation email is skipped for the post payment bookings (it is sent by another trigger)
    insert into task_queue(event_name, payload)
    select      'order_paid'
    ,           jsonb_build_object(
                    'locale', lower(a.locale)
                ,   'booker', null
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'phone', a.phone
                ,   'calendar', json_build_object(
                        'google', concat(
                            'https://www.google.com/calendar/render?action=TEMPLATE&sf=true&output=xml'
                        ,   '&text=', b.meeting_name
                        ,   '&dates=', (
                                to_char(b.booking_start at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                                || '/' ||
                                to_char(b.booking_end at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                            )
                        ,   '&details=', b.meeting_description
                        ,   '&location=', g.address
                        ,   '&ctz=', _timezone
                        ,   '&sprop=', 'https://asq.nl'
                        )
                    ,   'outlook', concat(
                            'https://outlook.office.com/calendar/0/deeplink/compose?'
                        ,   'body=', b.meeting_description
                        ,   '&location=', g.address
                        ,   '&startdt=', to_char(b.booking_start at time zone _timezone, 'YYYYMMDD"T"HH24MISS')
                        ,   '&enddt=', to_char(b.booking_end at time zone _timezone, 'YYYYMMDD"T"HH24MISS')
                        ,   '&subject=', b.meeting_name
                        ,   '&rru=addevent'
                        ,   '&path=https://asq.nl'
                        )
                    ,   'apple', concat(
                            'https://www.icloud.com/calendar/?action=template'
                        ,   '&title=', b.meeting_name
                        ,   '&location=', g.address
                        ,   '&desc=', b.meeting_description
                        ,   '&date=', (
                                to_char(b.booking_start at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                                || '/' ||
                                to_char(b.booking_end at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                            )
                        )
                    )
                ,   'cancellation_deadline', to_char(
                        o.ts_order_cancellation_dl at time zone _timezone
                    ,   'DD-MM-YYYY HH24:MI'
                    )
                ,   'coupon', json_build_object(
                        'coupon_id', b.booking_meta -> 'coupon' ->> 'coupon_id',
                        'coupon_code', b.booking_meta -> 'coupon' ->> 'coupon_code'
                    )
                ,   'booking', json_build_object(
                        'booking_id', b.booking_id
                    ,   'booking_start_hours', to_char(b.booking_start at time zone _timezone, 'HH24:MI')
                    ,   'booking_end_hours', to_char(b.booking_end at time zone _timezone, 'HH24:MI')
                    ,   'booking_date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY')
                    ,   'is_free', is_booking_free
                    ,   'is_prospect_booking', (b.booking_meta ->> 'is_prospect_booking')::boolean
                    ,   'attendees', b.attendees
                    )
                ,   'space', json_build_object(
                        'space_url', s.space_url
                    ,   'space_name', s.internal_name
                    ,   'venue_address', g.address
                    ,   'access_instructions', s.access_instructions
                    ,   'venue_contact_name', v.contact_name
                    ,   'venue_contact_number', v.contact_phone
                    ,   'venue_contact_email', v.contact_email
                    ,   'wifi_name', s.wifi_name
                    ,   'wifi_code', s.wifi_code
                    ,   'space_image', i.image_meta -> 'url'
                    )
                ,   'order_items', array_to_json(
                        array_agg(
                            json_build_object(
                                'quantity', oi.quantity,
                                'order_item_type', oi.order_item_type,
                                'system_service_type', ss.system_service_type,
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
                    )
                ,   'utm_tags', json_build_object(
                        'utm_campaign', 'booking_confirmation',
                        'utm_id', 'booking_confirmation',
                        'utm_medium', 'email',
                        'utm_source', rba.relation_type
                    )
                )
    from        booking b
    join        "order" o on b.booking_id = o.booking_id
    join        order_item oi on b.booking_id = oi.booking_id
    and         oi.order_item_type in ('CONFIGURATION'::bookingorderitemtypes, 'SERVICE'::bookingorderitemtypes)
    left join   system_service ss on ss.system_service_id = oi.reference_id
    and         oi.order_item_type = 'SERVICE'::bookingorderitemtypes
    join        "space" s on b.space_id = s.space_id
    left join   image i on i.entity_type = 'SPACE'::imageentitytypes
    and         i.entity_id = s.space_id
    and         i."order" = 0 -- main image
    join        venue v on s.venue_id = v.venue_id
    join        geo g on v.geo_id = g.geo_id
    join        rel_booking_account rba on b.booking_id = rba.booking_id
    join        account a on a.account_id = rba.account_id  -- recipients are booker and payer
    and         a.email_verified is true
    where       o.booking_id = NEW.booking_id
    and         not b.is_afterpay_requested
    group by    a.locale, a.first_name, a.email, a.phone, o.ts_order_cancellation_dl,
                s.space_url, s.internal_name, g.address, s.access_instructions,
                v.contact_name, v.contact_phone, s.wifi_name, s.wifi_code, i.image_meta,
                b.booking_id, b.booking_start, b.booking_end, a.account_id, rba.relation_type, s.is_prospect,
                b.attendees, v.contact_email
    on conflict do nothing;

    -- Send booking confirmation email to the host (and team members)
    -- The confirmation email is skipped for the post payment bookings (it is sent by another trigger)
    insert into task_queue(event_name, payload)
    select      'order_paid'
    ,           jsonb_build_object(
                    'locale', lower(a.locale)
                ,   'booker', (
                        select  json_build_object(
                            'name', concat(booker.first_name, ' ', booker.last_name)
                        ,   'phone', booker.phone
                        ,   'email', booker.email
                        )
                        from    account booker
                        join    rel_booking_account rba on booker.account_id = rba.account_id
                        where   rba.booking_id = b.booking_id
                        and     rba.relation_type = 'booker'::bookingaccountrelationtypes
                    )
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'phone', a.phone
                ,   'calendar', json_build_object(
                        'google', concat(
                            'https://www.google.com/calendar/render?action=TEMPLATE&sf=true&output=xml'
                        ,   '&text=', b.meeting_name
                        ,   '&dates=', (
                                to_char(b.booking_start at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                                || '/' ||
                                to_char(b.booking_end at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                            )
                        ,   '&details=', b.meeting_description
                        ,   '&location=', g.address
                        ,   '&ctz=', _timezone
                        ,   '&sprop=', 'https://asq.nl'
                        )
                    ,   'outlook', concat(
                            'https://outlook.office.com/calendar/0/deeplink/compose?'
                        ,   'body=', b.meeting_description
                        ,   '&location=', g.address
                        ,   '&startdt=', to_char(b.booking_start at time zone _timezone, 'YYYYMMDD"T"HH24MISS')
                        ,   '&enddt=', to_char(b.booking_end at time zone _timezone, 'YYYYMMDD"T"HH24MISS')
                        ,   '&subject=', b.meeting_name
                        ,   '&rru=addevent'
                        ,   '&path=https://asq.nl'
                        )
                    ,   'apple', concat(
                            'https://www.icloud.com/calendar/?action=template'
                        ,   '&title=', b.meeting_name
                        ,   '&location=', g.address
                        ,   '&desc=', b.meeting_description
                        ,   '&date=', (
                                to_char(b.booking_start at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                                || '/' ||
                                to_char(b.booking_end at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                            )
                        )
                    )
                ,   'cancellation_deadline', to_char(
                        o.ts_order_cancellation_dl at time zone _timezone
                    ,   'DD-MM-YYYY HH24:MI'
                    )
                ,   'coupon', json_build_object(
                        'coupon_id', b.booking_meta -> 'coupon' ->> 'coupon_id',
                        'coupon_code', b.booking_meta -> 'coupon' ->> 'coupon_code'
                    )
                ,   'booking', json_build_object(
                        'booking_id', b.booking_id
                    ,   'booking_start_hours', to_char(b.booking_start at time zone _timezone, 'HH24:MI')
                    ,   'booking_end_hours', to_char(b.booking_end at time zone _timezone, 'HH24:MI')
                    ,   'booking_date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY')
                    ,   'is_free', is_booking_free
                    ,   'is_prospect_booking', (b.booking_meta ->> 'is_prospect_booking')::boolean
                    ,   'attendees', b.attendees
                    )
                ,   'space', json_build_object(
                        'space_url', s.space_url
                    ,   'space_name', s.internal_name
                    ,   'venue_address', g.address
                    ,   'access_instructions', s.access_instructions
                    ,   'venue_contact_name', v.contact_name
                    ,   'venue_contact_number', v.contact_phone
                    ,   'venue_contact_email', v.contact_email
                    ,   'wifi_name', s.wifi_name
                    ,   'wifi_code', s.wifi_code
                    ,   'space_image', i.image_meta -> 'url'
                    )
                ,   'order_items', array_to_json(
                        array_agg(
                            json_build_object(
                                'quantity', oi.quantity,
                                'order_item_type', oi.order_item_type,
                                'system_service_type', ss.system_service_type,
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
                    )
                ,   'utm_tags', json_build_object(
                        'utm_campaign', 'booking_confirmation',
                        'utm_id', 'booking_confirmation',
                        'utm_medium', 'email',
                        'utm_source', 'vendor'
                    )
                )
    from        booking b
    join        "order" o on b.booking_id = o.booking_id
    join        order_item oi on b.booking_id = oi.booking_id
    and         oi.order_item_type in ('CONFIGURATION'::bookingorderitemtypes, 'SERVICE'::bookingorderitemtypes)
    left join   system_service ss on ss.system_service_id = oi.reference_id
    and         oi.order_item_type = 'SERVICE'::bookingorderitemtypes
    join        "space" s on b.space_id = s.space_id
    left join   image i on i.entity_type = 'SPACE'::imageentitytypes
    and         i.entity_id = s.space_id
    and         i."order" = 0 -- main image
    join        venue v on s.venue_id = v.venue_id
    join        geo g on v.geo_id = g.geo_id
    join        organisation org on b.organisation_id = org.organisation_id
    join        account_organisation_role aor on aor.organisation_id = org.organisation_id
    join        account a on aor.account_id = a.account_id  -- recipients are organisation members
    and         a.email_verified is true
    where       o.booking_id = NEW.booking_id
    and         not b.is_afterpay_requested
    group by    a.locale, a.first_name, a.email, a.phone, o.ts_order_cancellation_dl,
                s.space_url, s.internal_name, g.address, s.access_instructions,
                v.contact_name, v.contact_phone, s.wifi_name, s.wifi_code, i.image_meta,
                b.booking_id, b.booking_start, b.booking_end, a.account_id, s.is_prospect,
                b.attendees, v.contact_email
    on conflict do nothing;

    -- Send new booking email for the team members (for classic bookings only)
    insert into task_queue(event_name, payload)
    select      'direct_booking_created'
    ,           json_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'booking_id', b.booking_id
                ,   'venue_name', v.venue_name
                ,   'space_name', s.internal_name
                ,   'booking_start', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY HH24:MI')
                ,   'booking_end', to_char(b.booking_end at time zone _timezone, 'DD-MM-YYYY HH24:MI')
                ,   'ts_order_cancellation_dl', to_char(
                        o.ts_order_cancellation_dl at time zone _timezone, 'DD-MM-YYYY HH24:MI'
                    )
                ,   'email_token', generate_email_token_and_notify(a.account_id)
                ,   'utm_tags', json_build_object(
                        'utm_campaign', 'direct_booking_created',
                        'utm_id', 'direct_booking_created',
                        'utm_medium', 'email',
                        'utm_source', 'vendor'
                    )
                )
    from        "order" o
    join        booking b on o.booking_id = b.booking_id
    join        organisation org on b.organisation_id = org.organisation_id
    join        account_organisation_role aor on org.organisation_id = aor.organisation_id
    join        account a on a.account_id = aor.account_id  -- recipients are org members
    and         a.email_verified is true
    join        "space" s on b.space_id = s.space_id
    join        venue v on v.venue_id = s.venue_id
    where       b.booking_id = NEW.booking_id
    and         not b.is_afterpay_requested
    and         (b.booking_meta ->> 'is_prospect_booking')::boolean is not true
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_send_order_paid_emails
    after update of order_status on "order"
    for each row
    when (NEW.order_status = 'PAID' and OLD.order_status != 'PAID')
    execute procedure send_order_paid_emails();

create or replace function send_first_organisation_created_email()
returns trigger as $$
begin
    -- insert task_queue for the host
    insert into task_queue(event_name, payload)
    select  'first_organisation_created'
    ,       json_build_object(
                'locale', lower(a.locale)
            ,   'name', a.first_name
            ,   'email', a.email
            ,   'redirect_url', concat(l.domain, '/vendor') -- redirect URL for email action button
            ,   'utm_tags', json_build_object(
                    'utm_campaign', 'first_organisation_created',
                    'utm_id', 'first_organisation_created',
                    'utm_medium', 'email',
                    'utm_source', lower(a.account_state::text)
                )
            )
    from    account a
    join    account_organisation_role aor on a.account_id = aor.account_id
    join    "role" r on aor.role_id = r.role_id
    join    label l on l.label_id = 1
    where   aor.account_id = NEW.account_id
    and     r.role_id = NEW.role_id
    and     r.role_type = 'OWNER'::roletype
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_send_first_organisation_created_email
    after insert on account_organisation_role
    for each row
    when (NEW.role_id = 1)
    execute procedure send_first_organisation_created_email();

create or replace function send_booking_expired_emails()
returns trigger as $$
declare
    is_direct_booking boolean;
    is_prospect_booking boolean;
    guest_event_name eventnames;
    host_event_name eventnames;
    is_change_request boolean default false;
    original_booking_id int;
    _timezone text;
begin
    select  get_timezone() into _timezone;

    -- check if booking is prospect
    select  (b.booking_meta ->> 'is_prospect_booking')::boolean is true
    into    is_prospect_booking
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    where   o.order_id = NEW.order_id;

    -- check if booking is a change request
    select  OLD.is_on_change_mode is true and NEW.is_on_change_mode is false
    into    is_change_request;

    if is_change_request then
        original_booking_id = get_original_booking_id(NEW.booking_id);
    end if;

    -- distribute event messages depending on the order state
    if (NEW.order_state = 'EXPIRED'::orderstates and OLD.order_state = 'HOST_APPROVAL'::orderstates) then
        if is_prospect_booking then
            -- host didn't reply to the prospect booking request
            host_event_name := 'prospect_request_unsubscribed_for_host'::eventnames;
            guest_event_name := 'booking_request_expired_for_customer'::eventnames;
        elsif is_change_request then
            -- change request expired (host didn't reply)
            host_event_name := 'change_request_expired_for_host'::eventnames;
            guest_event_name := 'change_request_expired_for_customer'::eventnames;
        else
            -- booking request expired (host didn't reply)
            host_event_name := 'booking_request_expired_for_host'::eventnames;
            guest_event_name := 'booking_request_expired_for_customer'::eventnames;
        end if;

        select false into is_direct_booking;
    else
        -- direct booking expired (customer didn't pay)
        guest_event_name := 'booking_expired'::eventnames;
        select true into is_direct_booking;
    end if;

    -- insert task_queue for the guest
    insert into task_queue(event_name, payload)
    select  guest_event_name
    ,       json_build_object(
                'locale', lower(a.locale)
            ,   'name', a.first_name
            ,   'email', a.email
            ,   'venue_name', v.venue_name
            ,   'space_name', s.internal_name
            ,   'booking_id', case when is_change_request then original_booking_id else b.booking_id end
            ,   'booking_start', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY HH24:MI')
            ,   'booking_end', to_char(b.booking_end at time zone _timezone, 'DD-MM-YYYY HH24:MI')
            ,   'email_token', generate_email_token_and_notify(a.account_id)
            ,   'utm_tags', json_build_object(
                    'utm_campaign', guest_event_name::varchar,
                    'utm_id', guest_event_name::varchar,
                    'utm_medium', 'email',
                    'utm_source', 'booker'
                )
            )
    from    booking b
    join    rel_booking_account rba on b.booking_id = rba.booking_id
    and     rba.relation_type = 'booker'::bookingaccountrelationtypes  -- recipient is booker
    join    account a on a.account_id = rba.account_id
    and     a.email_verified  -- email must be verified to get the message
    join    "space" s on b.space_id = s.space_id
    join    venue v on v.venue_id = s.venue_id
    where   b.booking_id = NEW.booking_id
    on conflict do nothing;

    if is_direct_booking is false then
        -- insert task_queue for the organisation members
        insert into task_queue(event_name, payload)
        select  host_event_name
        ,       json_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'venue_name', v.venue_name
                ,   'space_name', s.internal_name
                ,   'booking_id', case when is_change_request then original_booking_id else b.booking_id end
                ,   'email_token', generate_email_token_and_notify(a.account_id)
                ,   'utm_tags', json_build_object(
                        'utm_campaign', host_event_name::varchar,
                        'utm_id', host_event_name::varchar,
                        'utm_medium', 'email',
                        'utm_source', 'vendor'
                    )
                )
        from        booking b
        join        "space" s on b.space_id = s.space_id
        join        venue v on v.venue_id = s.venue_id
        join        organisation o on b.organisation_id = o.organisation_id
        join        account_organisation_role aor on o.organisation_id = aor.organisation_id
        join        account a on aor.account_id = a.account_id  -- recipients are organisation members
        and         a.email_verified  -- email must be verified to get the message
        where       b.booking_id = NEW.booking_id
        on conflict do nothing;
    end if;

    if is_prospect_booking is true then
        -- insert task_queue for the organisation members
        insert into task_queue(event_name, payload)
        select  host_event_name
        ,       json_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'venue_name', v.venue_name
                )
        from    booking b
        join    "space" s on b.space_id = s.space_id
        join    venue v on s.venue_id = v.venue_id
        join    organisation o on b.organisation_id = o.organisation_id and v.organisation_id = o.organisation_id
        join    account_organisation_role aor on o.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        and     a.email_verified  -- email must be verified
        where   b.booking_id = NEW.booking_id
        and     not exists(
            select  1
            from    task_queue tq
            where   tq.event_name = host_event_name::varchar
            and     (tq.payload ->> 'booking_id')::int = NEW.booking_id
        )
        on conflict do nothing;
    end if;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_send_booking_expired_emails
    after update of order_status on "order"
    for each row
    when (NEW.order_status = 'EXPIRED' and OLD.order_status <> 'EXPIRED')
    execute procedure send_booking_expired_emails();

create or replace function send_booking_request_declined_email()
returns trigger as $$
declare
    is_change_request boolean default false;
    event_name eventnames;
    original_booking_id int;
    _timezone text;
begin
    select get_timezone() into _timezone;

    -- define if the declined booking is a change request
    select  OLD.is_on_change_mode is true
    into    is_change_request
    from    booking b
    where   b.booking_id = NEW.booking_id
    and     b.origin_id is not null;

    if is_change_request then
        event_name := 'change_request_declined'::eventnames;
        original_booking_id = get_original_booking_id(NEW.booking_id);
    else
        event_name := 'booking_request_declined'::eventnames;
    end if;

    -- insert task_queue for the guest
    insert into task_queue(event_name, payload)
    select  event_name
    ,       json_build_object(
                'locale', lower(a.locale)
            ,   'name', a.first_name
            ,   'email', a.email
            ,   'phone', a.phone
            ,   'venue_name', v.venue_name
            ,   'booking_start', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY HH24:MI')
            ,   'booking_end', to_char(b.booking_end at time zone _timezone, 'DD-MM-YYYY HH24:MI')
            ,   'booking_id', case when is_change_request then original_booking_id else b.booking_id end
            ,   'cancellation_reason', b.cancellation_reason
            ,   'email_token', generate_email_token_and_notify(a.account_id)
            ,   'utm_tags', json_build_object(
                    'utm_campaign', 'booking_request_declined',
                    'utm_id', 'booking_request_declined',
                    'utm_medium', 'email',
                    'utm_source', 'booker'
                )
            )
    from    booking b
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    join    rel_booking_account rba on b.booking_id = rba.booking_id
    and     rba.relation_type = 'booker'::bookingaccountrelationtypes  -- recipient is booker
    join    account a on rba.account_id = a.account_id
    and     a.email_verified  -- email must be verified
    where   b.booking_id = NEW.booking_id
    on conflict do nothing;

    -- insert `prospect_request_unsubscribed_for_host` task for the vendor
    insert into task_queue(event_name, payload)
    select  'prospect_request_unsubscribed_for_host'
    ,       json_build_object(
                'locale', lower(a.locale)
            ,   'name', a.first_name
            ,   'email', a.email
            ,   'venue_name', v.venue_name
            )
    from    booking b
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    join    organisation o on b.organisation_id = o.organisation_id and v.organisation_id = o.organisation_id
    join    account_organisation_role aor on o.organisation_id = aor.organisation_id
    join    account a on aor.account_id = a.account_id
    and     a.email_verified  -- email must be verified
    where   b.booking_id = NEW.booking_id
    and     (b.booking_meta ->> 'is_opted_out')::boolean is true
    and     b.origin_id is null
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_send_booking_request_declined_email
    after update of booking_status on booking
    for each row
    when (NEW.booking_status = 'DECLINED' and NEW.booking_type = 'REQUEST')
    execute procedure send_booking_request_declined_email();

create or replace function send_booking_request_approved_email()
returns trigger as $$
declare
    evt_name varchar;
    _timezone text;
begin
    select get_timezone() into _timezone;

    -- define event name
    select  case when (b.is_afterpay_requested)
            then 'post_payment_request_approved'
            when (b.booking_meta ->> 'is_prospect_booking')::boolean is true
            then 'prospect_request_approved_for_guest'
            else 'booking_request_approved'
            end
    into    evt_name
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    join    "space" s on b.space_id = s.space_id
    where   o.order_id = NEW.order_id;

    -- Send booking request approved email to the guest
    insert into task_queue(event_name, payload)
    select  evt_name
    ,       json_build_object(
                'locale', lower(a.locale)
            ,   'name', a.first_name
            ,   'email', a.email
            ,   'phone', a.phone
            ,   'space_name', s.internal_name
            ,   'venue_name', v.venue_name
            ,   'booking_date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY')
            ,   'booking_start', to_char(b.booking_start at time zone _timezone, 'HH24:MI')
            ,   'booking_end', to_char(b.booking_end at time zone _timezone, 'HH24:MI')
            ,   'booking_id', b.booking_id
            ,   'email_token', generate_email_token_and_notify(a.account_id)
            ,   'utm_tags', json_build_object(
                    'utm_campaign', evt_name,
                    'utm_id', evt_name,
                    'utm_medium', 'email',
                    'utm_source', 'booker'
                )
            )
    from    "order" o
    join    booking b on o.booking_id = b.booking_id
    join    rel_booking_account rba on b.booking_id = rba.booking_id
    and     rba.relation_type = 'booker'::bookingaccountrelationtypes  -- recipient is booker
    join    account a on rba.account_id = a.account_id
    and     a.email_verified -- email must be verified
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    where   b.booking_id = NEW.booking_id
    on conflict do nothing;

    -- Send booking confirmation email to the booker
    -- The confirmation email is skipped for the post payment bookings (it is sent by another trigger)
    insert into task_queue(event_name, payload)
    select      'order_paid'
    ,           jsonb_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'phone', a.phone
                ,   'cancellation_deadline', to_char(
                        o.ts_order_cancellation_dl at time zone _timezone
                    ,   'DD-MM-YYYY HH24:MI'
                    )
                ,   'booking', json_build_object(
                        'booking_id', b.booking_id
                    ,   'booking_start_hours', to_char(b.booking_start at time zone _timezone, 'HH24:MI')
                    ,   'booking_end_hours', to_char(b.booking_end at time zone _timezone, 'HH24:MI')
                    ,   'booking_date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY')
                    ,   'is_afterpay_requested', b.is_afterpay_requested
                    ,   'attendees', b.attendees
                    )
                ,   'calendar', json_build_object(
                        'google', concat(
                            'https://www.google.com/calendar/render?action=TEMPLATE&sf=true&output=xml'
                        ,   '&text=', b.meeting_name
                        ,   '&dates=', (
                                to_char(b.booking_start at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                                || '/' ||
                                to_char(b.booking_end at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                            )
                        ,   '&details=', b.meeting_description
                        ,   '&location=', g.address
                        ,   '&ctz=', _timezone
                        ,   '&sprop=', 'https://asq.nl'
                        )
                    ,   'outlook', concat(
                            'https://outlook.office.com/calendar/0/deeplink/compose?'
                        ,   'body=', b.meeting_description
                        ,   '&location=', g.address
                        ,   '&startdt=', to_char(b.booking_start at time zone _timezone, 'YYYYMMDD"T"HH24MISS')
                        ,   '&enddt=', to_char(b.booking_end at time zone _timezone, 'YYYYMMDD"T"HH24MISS')
                        ,   '&subject=', b.meeting_name
                        ,   '&rru=addevent'
                        ,   '&path=https://asq.nl'
                        )
                    ,   'apple', concat(
                            'https://www.icloud.com/calendar/?action=template'
                        ,   '&title=', b.meeting_name
                        ,   '&location=', g.address
                        ,   '&desc=', b.meeting_description
                        ,   '&date=', (
                                to_char(b.booking_start at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                                || '/' ||
                                to_char(b.booking_end at time zone _timezone, 'YYYYMMDD"T"HH24MISS"Z"')
                            )
                        )
                    )
                ,   'space', json_build_object(
                        'space_url', s.space_url
                    ,   'space_name', s.internal_name
                    ,   'venue_address', g.address
                    ,   'access_instructions', s.access_instructions
                    ,   'venue_contact_name', v.contact_name
                    ,   'venue_contact_number', v.contact_phone
                    ,   'wifi_name', s.wifi_name
                    ,   'wifi_code', s.wifi_code
                    ,   'space_image', i.image_meta -> 'url'
                    )
                ,   'order_items', array_to_json(
                        array_agg(
                            json_build_object(
                                'quantity', oi.quantity,
                                'order_item_type', oi.order_item_type,
                                'system_service_type', ss.system_service_type,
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
                    )
                ,   'email_token', generate_email_token_and_notify(a.account_id)
                ,   'utm_tags', json_build_object(
                        'utm_campaign', 'booking_confirmation',
                        'utm_id', 'booking_confirmation',
                        'utm_medium', 'email',
                        'utm_source', rba.relation_type
                    )
                )
    from        booking b
    join        "order" o on b.booking_id = o.booking_id
    join        order_item oi on b.booking_id = oi.booking_id
    and         oi.order_item_type in ('CONFIGURATION'::bookingorderitemtypes, 'SERVICE'::bookingorderitemtypes)
    left join   system_service ss on ss.system_service_id = oi.reference_id
    and         oi.order_item_type = 'SERVICE'::bookingorderitemtypes
    join        "space" s on b.space_id = s.space_id
    left join   image i on i.entity_type = 'SPACE'::imageentitytypes
    and         i.entity_id = s.space_id
    and         i."order" = 0 -- main image
    join        venue v on s.venue_id = v.venue_id
    join        geo g on v.geo_id = g.geo_id
    join        rel_booking_account rba on b.booking_id = rba.booking_id
    join        account a on a.account_id = rba.account_id  -- recipients are booker and payer
    and         a.email_verified is true
    where       o.booking_id = NEW.booking_id
    and         b.is_afterpay_requested
    group by    a.locale, a.first_name, a.email, a.phone, o.ts_order_cancellation_dl,
                s.space_url, s.internal_name, g.address, s.access_instructions,
                v.contact_name, v.contact_phone, s.wifi_name, s.wifi_code, i.image_meta,
                b.booking_id, b.booking_start, b.booking_end, a.account_id, rba.relation_type, b.attendees
    on conflict do nothing;

    -- insert task_queue for the team members (booking confirmation)
    insert into task_queue(event_name, payload)
    select      'post_payment_confirmation_for_host'
    ,           json_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'space', json_build_object(
                        'space_name', s.internal_name,
                        'space_url', s.space_url,
                        'venue_address', g.address,
                        'space_image', i.image_meta -> 'url'
                    )
                ,   'booking', json_build_object(
                        'booking_id', b.booking_id,
                        'booker_name', concat(booker.first_name, ' ', booker.last_name),
                        'booker_phone', booker.phone,
                        'date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY'),
                        'start', to_char(b.booking_start at time zone _timezone, 'HH24:MI'),
                        'end', to_char(b.booking_end at time zone _timezone, 'HH24:MI')
                    )
                ,   'order', json_build_object(
                        'service_fee', o.service_fee,
                        'order_total_vat_excl', o.order_total_vat_excl,
                        'vat_total', o.vat_total,
                        'order_total', o.order_total,
                        'discount_total', o.discount_total
                    )
                ,   'order_items', array_to_json(
                            array_agg(
                                json_build_object(
                                    'quantity', oi.quantity,
                                    'order_item_type', oi.order_item_type,
                                    'system_service_type', ss.system_service_type,
                                    'space_name', case when oi.order_item_type = 'SPACE' then (
                                        s.internal_name
                                    ) end,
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
                                    ) end,
                                    'vat_rate', oi.vat_rate,
                                    'order_item_price', oi.order_item_price,
                                    'order_item_total_vat_excl', oi.order_item_price
                                )
                            )
                        )
                ,   'email_token', generate_email_token_and_notify(a.account_id)
                ,   'utm_tags', json_build_object(
                        'utm_campaign', 'post_payment_confirmation_for_host',
                        'utm_id', 'post_payment_confirmation_for_host',
                        'utm_medium', 'email',
                        'utm_source', 'vendor'
                    )
                )
    from        "order" o
    join        booking b on o.booking_id = b.booking_id
    join        order_item oi on b.booking_id = oi.booking_id
    left join   system_service ss on ss.system_service_id = oi.reference_id
    and         oi.order_item_type = 'SERVICE'::bookingorderitemtypes
    join        organisation org on b.organisation_id = org.organisation_id
    join        account_organisation_role aor on org.organisation_id = aor.organisation_id
    join        account a on aor.account_id = a.account_id
    and         a.email_verified -- email must be verified
    join        "space" s on b.space_id = s.space_id
    join        venue v on s.venue_id = v.venue_id
    join        geo g on v.geo_id = g.geo_id
    join        image i on s.space_id = i.entity_id and i."order" = 0 and i.entity_type = 'SPACE'::imageentitytypes
    join        rel_booking_account rba on rba.booking_id = b.booking_id
    join        account as booker on rba.account_id = booker.account_id
    and         rba.relation_type = 'booker'::bookingaccountrelationtypes
    where       b.booking_id = NEW.booking_id
    and         b.is_afterpay_requested
    group by    a.locale, a.first_name, a.email, s.internal_name, s.space_url, g.address, i.image_meta, b.booking_id,
                booker.last_name, booker.first_name, booker.phone, o.service_fee, o.order_total_vat_excl,
                o.vat_total, o.order_total, o.discount_total, a.account_id
    on conflict do nothing;

    -- insert task_queue for the team members (prospect booking approved)
    insert into task_queue(event_name, payload)
    select      'prospect_request_approved_for_host'
    ,           json_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'email_token', generate_email_token_and_notify(a.account_id)
                ,   'redirect_url', concat(
                            l.scheme
                        ,   '://'
                        ,   l.host
                        ,   '?email_token='
                        ,   generate_email_token_and_notify(a.account_id)
                        ,   '&redirect_url='
                        ,   '/notifications/'
                    )
                ,   'utm_tags', json_build_object(
                        'utm_campaign', 'prospect_request_approved_for_host',
                        'utm_id', 'prospect_request_approved_for_host',
                        'utm_medium', 'email',
                        'utm_source', 'vendor'
                    )
                )
    from        booking b
    join        organisation org on b.organisation_id = org.organisation_id
    join        account_organisation_role aor on org.organisation_id = aor.organisation_id
    join        account a on aor.account_id = a.account_id
    join        label l on true
    and         a.email_verified -- email must be verified
    where       b.booking_id = NEW.booking_id
    and         (b.booking_meta ->> 'is_prospect_booking')::boolean is true
    group by    a.locale, a.first_name, a.email, b.booking_id, a.account_id, l.scheme, l."host"
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_send_booking_request_approved_email
    after update of order_state on "order"
    for each row
    when (OLD.order_state = 'HOST_APPROVAL' and (NEW.order_state = 'PAYMENT_PENDING' or NEW.order_state = 'PAID'))
    execute procedure send_booking_request_approved_email();

create or replace function send_booking_cancelled_emails()
returns trigger as $$
declare
    is_unpaid_booking_request boolean;
    is_change_request boolean default false;
    original_booking_id int;
    guest_event_name eventnames;
    host_event_name eventnames;
    _timezone text;
begin
    select get_timezone() into _timezone;

    -- define if the booking is unpaid booking request
    select  case when (
                b.booking_type = 'REQUEST'::bookingtypes
                and OLD.order_state in ('HOST_APPROVAL'::orderstates, 'PAYMENT_PENDING'::orderstates)
                and OLD.order_status != 'PAID'::orderstatuses
            ) then true else false end
    into    is_unpaid_booking_request
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    where   o.order_id = NEW.order_id;

    -- define if the booking was a change request
    select  OLD.is_on_change_mode is true and NEW.is_on_change_mode is false
    into    is_change_request;

    if is_change_request then
        original_booking_id = get_original_booking_id(NEW.booking_id);
    end if;

    if (NEW.order_state = 'CLOSED_BY_CUSTOMER'::orderstates) then -- check only bookings canceled by the guests
        if (is_unpaid_booking_request) then
            -- Send email to the host when any unpaid booking request is canceled
            host_event_name := 'booking_request_cancelled'::eventnames;
        end if;

        if is_change_request then
            host_event_name := 'change_request_cancelled_by_customer'::eventnames;
        end if;

        -- Paid bookings
        if (NEW.order_status = 'REFUNDED') then
            -- Send email to the host when any paid booking is canceled within the cancellation deadline
            -- (full refund for guest)
            host_event_name := 'booking_cancelled_by_customer_with_refund'::eventnames;
        end if;

        if (NEW.order_status = 'PAID') then
            -- Send email to the host when any paid booking is canceled outside the cancellation deadline
            -- (no refund for guest)
            host_event_name := 'booking_cancelled_by_customer_without_refund'::eventnames;
        end if;

        if (host_event_name is not null) then
            -- insert task_queue records for the organisation members (organisation owner and team members)
            insert into task_queue(event_name, payload)
            select      host_event_name
            ,           json_build_object(
                                'locale', lower(a.locale)
                            ,   'name', a.first_name
                            ,   'email', a.email
                            ,   'phone', a.phone
                            ,   'space_name', s.internal_name
                            ,   'venue_name', v.venue_name
                            ,   'booking_id', case when is_change_request then original_booking_id else b.booking_id end
                            ,   'booking_date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY')
                            ,   'booking_start', to_char(b.booking_start at time zone _timezone, 'HH24:MI')
                            ,   'booking_end', to_char(b.booking_end at time zone _timezone, 'HH24:MI')
                            ,   'cancellation_reason', b.cancellation_reason
                            ,   'email_token', generate_email_token_and_notify(a.account_id)
                            ,   'utm_tags', json_build_object(
                                    'utm_campaign', host_event_name::varchar,
                                    'utm_id', host_event_name::varchar,
                                    'utm_medium', 'email',
                                    'utm_source', 'vendor'
                                )
                            )
            from        booking b
            join        "order" o on b.booking_id = o.booking_id
            and         o.booking_id = b.booking_id
            join        organisation org on b.organisation_id = org.organisation_id
            join        account_organisation_role aor on org.organisation_id = aor.organisation_id  -- recipients are organisation members
            join        venue v on org.organisation_id = v.organisation_id
            join        "space" s on v.venue_id = s.venue_id and s.space_id = b.space_id
            join        account a on a.account_id = aor.account_id
            and         (a.email_verified or a.phone_verified)
            where       o.order_id = NEW.order_id
            on conflict do nothing;
        end if;
    end if;

    if (NEW.order_state = 'CLOSED_BY_HOST'::orderstates) then -- check only bookings canceled by the hosts
        if (is_unpaid_booking_request) then
            -- Send email to the host when any unpaid booking request is canceled
            guest_event_name := 'booking_request_cancelled'::eventnames;
        end if;

        if is_change_request then
            guest_event_name := 'change_request_cancelled_by_host'::eventnames;
        end if;

        -- Paid bookings
        if (NEW.order_status = 'REFUNDED') then
            -- Send email to the host when any paid booking is canceled within the cancellation deadline
            -- (full refund for guest)
            guest_event_name := 'booking_cancelled_by_host'::eventnames;
        end if;

        if (guest_event_name is not null) then
            -- insert task_queue records for the bookers (booker and payer)
            insert into task_queue(event_name, payload)
            select      guest_event_name
            ,           json_build_object(
                                'locale', lower(a.locale)
                            ,   'name', a.first_name
                            ,   'email', a.email
                            ,   'phone', a.phone
                            ,   'space_name', s.internal_name
                            ,   'venue_name', v.venue_name
                            ,   'booking_id', case when is_change_request then original_booking_id else b.booking_id end
                            ,   'booking_date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY')
                            ,   'booking_start', to_char(b.booking_start at time zone _timezone, 'HH24:MI')
                            ,   'booking_end', to_char(b.booking_end at time zone _timezone, 'HH24:MI')
                            ,   'cancellation_reason', b.cancellation_reason
                            ,   'email_token', generate_email_token_and_notify(a.account_id)
                            ,   'utm_tags', json_build_object(
                                    'utm_campaign', guest_event_name::varchar,
                                    'utm_id', guest_event_name::varchar,
                                    'utm_medium', 'email',
                                    'utm_source', 'vendor'
                                )
                            )
            from        booking b
            join        "order" o on b.booking_id = o.booking_id
            and         o.booking_id = b.booking_id
            join        rel_booking_account rba on rba.booking_id = b.booking_id
            join        account a on rba.account_id = a.account_id  -- recipients are booker and payer
            join        "space" s on b.space_id = s.space_id
            join        venue v on s.venue_id = v.venue_id
            and         (a.email_verified or a.phone_verified)
            where       o.order_id = NEW.order_id
            on conflict do nothing;
        end if;
    end if;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_send_booking_cancelled_emails
after update of order_state on "order"
for each row
when    (
            (
                (
                    NEW.order_state = 'CLOSED_BY_CUSTOMER'::orderstates
                    and
                    OLD.order_state <> 'CLOSED_BY_CUSTOMER'::orderstates
                )
                or
                (
                    NEW.order_state = 'CLOSED_BY_HOST'::orderstates
                    and
                    OLD.order_state <> 'CLOSED_BY_HOST'::orderstates
                )
            )
            and
            NEW.order_status != 'DECLINED'::orderstatuses
        )
execute procedure send_booking_cancelled_emails();

create or replace function send_booking_request_created_emails()
returns trigger as $$
declare
    is_change_request boolean default false;
    is_space_prospect boolean default false;
    guest_event_name eventnames;
    host_event_name eventnames;
    _timezone text;
begin
    select get_timezone() into _timezone;

    -- define if the inserted booking is a change request
    select  b.is_on_change_mode
    into    is_change_request
    from    "order" o
    join    booking b on b.booking_id = o.booking_id
    where   o.order_id = NEW.order_id
    and     b.origin_id is not null;

    -- define if the space is prospect
    select  true
    into    is_space_prospect
    from    "space" s
    join    booking b on s.space_id = b.space_id
    join    "order" o on b.booking_id = o.booking_id
    where   o.order_id = NEW.order_id
    and     s.is_prospect = true;

    if is_change_request then
        guest_event_name := 'change_request_created_for_customer'::eventnames;
        host_event_name := 'change_request_created_for_host'::eventnames;
    else
        if is_space_prospect then
            guest_event_name := 'prospect_request_created_for_customer'::eventnames;
            host_event_name := 'prospect_request_created_for_host'::eventnames;
        else
            guest_event_name := 'booking_request_created_for_customer'::eventnames;
            host_event_name := 'booking_request_created_for_host'::eventnames;
        end if;
    end if;

    -- insert task_queue for the booker
    insert into task_queue(event_name, payload)
    select      guest_event_name
    ,           jsonb_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'host_approval_th', s.host_approval_th
                ,   'email_token', generate_email_token_and_notify(a.account_id)
                )
    from        booking b
    join        rel_booking_account rba on b.booking_id = rba.booking_id
    and         rba.relation_type = 'booker'::bookingaccountrelationtypes  -- recipient is booker
    join        account a on rba.account_id = a.account_id
    and         a.email_verified is true
    join        "space" s on b.space_id = s.space_id
    join        "order" o on b.booking_id = o.booking_id
    where       o.order_id = NEW.order_id
    and         b.booking_type = 'REQUEST'::bookingtypes
    and         b.booking_status = 'PENDING'::bookingstatuses
    on conflict do nothing;

    -- insert task_queue records for the organisation members (organisation owner and team members)
    insert into task_queue(event_name, payload)
    select      host_event_name
    ,           json_build_object(
                    'locale', lower(a.locale)
                    ,   'name', a.first_name
                    ,   'email', a.email
                    ,   'phone', a.phone
                    ,   'space_name', s.internal_name
                    ,   'venue_name', v.venue_name
                    ,   'booking_id', b.booking_id
                    ,   'booking_start', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY HH24:MI')
                    ,   'booking_end', to_char(b.booking_end at time zone _timezone, 'DD-MM-YYYY HH24:MI')
                    ,   'host_approval_th', s.host_approval_th
                    ,   'ts_host_approval_dl', to_char(o.ts_host_approval_dl at time zone _timezone, 'DD-MM-YYYY HH24:MI')
                    ,   'landing_page_link', concat(
                            'https://'
                        ,   'get.asq.nl/boekingsaanvraag-bekijken/'
                        ,   '?campaign_source=onboarding_first_email_version_1'
                        ,   '&campaign_medium=email'
                        ,   '&campaign_name='
                        ,   encode_uri(v.venue_name)
                        ,   '&campaign_id=claim_listing'
                        ,   '&scheme='
                        ,   l.scheme
                        ,   '&host='
                        ,   l.host
                        ,   '&email_token='
                        ,   generate_email_token_and_notify(a.account_id)
                        ,   '&redirect_url='
                        ,   concat('/bookings/', b.booking_id::varchar)
                    )
                    ,   'email_token', generate_email_token_and_notify(a.account_id)
                )
    from        booking b
    join        "order" o on b.booking_id = o.booking_id
    join        organisation org on b.organisation_id = org.organisation_id
    join        account_organisation_role aor on org.organisation_id = aor.organisation_id
    join        account a on a.account_id = aor.account_id  -- recipients are organisation members
    join        "label" l on true
    and         a.email_verified is true
    join        "space" s on s.space_id = b.space_id
    join        venue v on v.venue_id = s.venue_id
    where       b.booking_id = NEW.booking_id
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_send_booking_request_created_emails
    after update of order_status on "order"
    for each row
    when (OLD.order_status = 'DRAFT' and NEW.order_status = 'PENDING' and NEW.order_state = 'HOST_APPROVAL')
    execute procedure send_booking_request_created_emails();

create or replace function send_payment_overdue_emails()
returns void as $$
begin
    -- insert `task_queue` for the vendor, the post payment overdue reminder
    insert into task_queue(event_name, payload)
    select  'post_payment_overdue_coming'
    ,       json_build_object(
                'locale', lower(a.locale)
            ,   'name', a.first_name
            ,   'email', a.email
            ,   'phone', a.phone
            ,   'venue_name', v.venue_name
            ,   'payment_deadline', to_char(
                    o.ts_payment_expiration_dl at time zone get_timezone()
                ,   'DD-MM-YYYY HH24:MI'
                )
            ,   'booking_id', b.booking_id
            ,   'email_token', generate_email_token_and_notify(a.account_id)
            ,   'utm_tags', json_build_object(
                    'utm_campaign', 'post_payment_overdue_coming',
                    'utm_id', 'post_payment_overdue_coming',
                    'utm_medium', 'email',
                    'utm_source', 'vendor'
                )
            )
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    join    organisation org on b.organisation_id = org.organisation_id
    join    account_organisation_role aor on org.organisation_id = aor.organisation_id
    join    account a on aor.account_id = a.account_id
    join    "role" r on aor.role_id = r.role_id
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    where   b.is_afterpay_requested is true
    and     b.booking_status = 'PASSED'::bookingstatuses
    and     o.order_status = 'PASSED'::orderstatuses
    and     o.order_state = 'PAYMENT_PENDING'::orderstates
    and     (
                now() <= o.ts_payment_expiration_dl
                and
                extract(
                    epoch from (o.ts_payment_expiration_dl - now())
                ) / 3600 < 24 -- only if there is less than 1 day before the payment deadline
            )
    and     r.role_type = 'OWNER'::roletype;

    -- insert `task_queue` for the vendor, the post payment overdue violated
    insert into task_queue(event_name, payload)
    select  'post_payment_overdue'
    ,       json_build_object(
                'locale', lower(a.locale)
            ,   'name', a.first_name
            ,   'email', a.email
            ,   'phone', a.phone
            ,   'venue_name', v.venue_name
            ,   'booking_id', b.booking_id
            ,   'email_token', generate_email_token_and_notify(a.account_id)
            ,   'utm_tags', json_build_object(
                    'utm_campaign', 'post_payment_overdue',
                    'utm_id', 'post_payment_overdue',
                    'utm_medium', 'email',
                    'utm_source', 'vendor'
                )
            )
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    join    organisation org on b.organisation_id = org.organisation_id
    join    account_organisation_role aor on org.organisation_id = aor.organisation_id
    join    account a on aor.account_id = a.account_id
    join    "role" r on aor.role_id = r.role_id
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    where   b.is_afterpay_requested is true
    and     b.booking_status = 'PASSED'::bookingstatuses
    and     o.order_status = 'PASSED'::orderstatuses
    and     o.order_state = 'PAYMENT_PENDING'::orderstates
    and     now() > o.ts_payment_expiration_dl -- only if payment deadline is passed
    and     r.role_type = 'OWNER'::roletype;
end
$$
language PLPGSQL;

create or replace function inform_organisation_rating_changed()
returns trigger as $$
begin
    -- rating changes from positive to 0
    if NEW.score = 0 and OLD.score != 0 then
        -- deactivate all organisation locations
        update  "space" s
        set     is_active = false
        ,       ts_updated = now()
        where   s.space_id in (
                    select  s2.space_id
                    from    "space" s2
                    join    venue v on s2.venue_id = v.venue_id
                    join    organisation o on v.organisation_id = o.organisation_id
                    where   o.organisation_id = NEW.organisation_id
                );

        update  venue v
        set     is_active = false
        ,       ts_updated = now()
        where   v.organisation_id = NEW.organisation_id;

        -- add action card
        insert into event_notification(account_id, organisation_id, event_type, event_status, event_name)
        select  a.account_id
        ,       o.organisation_id
        ,       'ACTION'::eventtypes
        ,       'ACTIVE'::eventstatuses
        ,       'organisation_banned'::eventnames
        from    account a
        join    account_organisation_role aor on a.account_id = aor.account_id
        join    organisation o on aor.organisation_id = o.organisation_id
        where   o.organisation_id = NEW.organisation_id
        and     not exists(
                    select  1
                    from    event_notification en
                    where   en.organisation_id = o.organisation_id
                    and     en.event_name = 'organisation_banned'::eventnames
                    and     en.event_status = 'ACTIVE'::eventstatuses
                );

        -- send email to the organisation members
        insert into task_queue(event_name, payload)
        select  'organisation_banned'
        ,       json_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'phone', a.phone
                ,   'organisation_name', o.organisation_name
                ,   'button_link', concat(
                            l.scheme
                        ,   '://'
                        ,   l.host
                        ,   '?email_token='
                        ,   generate_email_token_and_notify(a.account_id)
                        ,	'&redirect_url='
                        ,	'/chat'
                        ,	'&utm_campaign=organisation_banned'
                        ,   '&utm_id=organisation_banned'
                        ,   '&utm_medium=email'
                        ,   '&utm_source=vendor'
                        )
                )
        from    account a
        join    account_organisation_role aor on a.account_id = aor.account_id
        join    organisation o on aor.organisation_id = o.organisation_id
        join    organisation_reliability_rating orr on o.organisation_id = orr.organisation_id
        join    label l on true
        where   orr.organisation_id = NEW.organisation_id;
    end if;

    -- rating drops to 2
    if NEW.score = 2 and OLD.score > 2 then
        -- add notification card
        insert into event_notification(account_id, organisation_id, event_type, event_status, event_name)
        select  a.account_id
        ,       o.organisation_id
        ,       'NOTIFICATION'::eventtypes
        ,       'PERFORMED'::eventstatuses
        ,       'organisation_rating_critical'::eventnames
        from    account a
        join    account_organisation_role aor on a.account_id = aor.account_id
        join    organisation o on aor.organisation_id = o.organisation_id
        where   o.organisation_id = NEW.organisation_id
        and     not exists(
                    select  1
                    from    event_notification en
                    where   en.organisation_id = o.organisation_id
                    and     en.event_name = 'organisation_rating_critical'::eventnames
                    and     en.event_type = 'NOTIFICATION'::eventtypes
                    and     en.is_read = false
                );

        -- send email to the organisation members
        insert into task_queue(event_name, payload)
        select  'organisation_rating_critical'
        ,       json_build_object(
                    'locale', lower(a.locale)
                ,   'name', a.first_name
                ,   'email', a.email
                ,   'phone', a.phone
                ,   'organisation_name', o.organisation_name
                ,   'button_link', concat(
                            l.scheme
                        ,   '://'
                        ,   l.host
                        ,   '?email_token='
                        ,   generate_email_token_and_notify(a.account_id)
                        ,	'&redirect_url='
                        ,	'/profile/organisation'
                        ,	'&utm_campaign=organisation_rating_critical'
                        ,   '&utm_id=organisation_rating_critical'
                        ,   '&utm_medium=email'
                        ,   '&utm_source=vendor'
                        )
                )
        from    account a
        join    account_organisation_role aor on a.account_id = aor.account_id
        join    organisation o on aor.organisation_id = o.organisation_id
        join    organisation_reliability_rating orr on o.organisation_id = orr.organisation_id
        join    label l on true
        where   orr.organisation_id = NEW.organisation_id;
    end if;

    -- rating changes from 2 to higher
    if NEW.score > 2 and OLD.score = 2 then
        -- remove ban action card
        update  event_notification en
        set     event_status = 'PERFORMED'::eventstatuses
        ,       is_deleted = true
        ,       is_read = true
        ,       ts_updated = now()
        where   en.organisation_id = NEW.organisation_id
        and     en.event_name = 'organisation_rating_critical'::eventnames;
    end if;

    -- rating changes from 0 to positive
    if NEW.score > 0 and OLD.score = 0 then
        -- remove ban action card
        update  event_notification en
        set     event_status = 'PERFORMED'::eventstatuses
        ,       is_deleted = true
        ,       is_read = true
        ,       ts_updated = now()
        where   en.organisation_id = NEW.organisation_id
        and     en.event_name = 'organisation_banned'::eventnames;
    end if;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_organisation_rating_changed
    after update of score on organisation_reliability_rating
    for each row
    when (NEW.score != OLD.score)
    execute procedure inform_organisation_rating_changed();

create or replace function send_post_payment_invoice_emails()
returns trigger as $$
declare
    _timezone text;
begin
    select get_timezone() into _timezone;

    -- send the invoice to the hosts when the event is finished and booking is with the post payment
    insert into task_queue(event_name, payload)
    select  'payment_invoice'
    ,       jsonb_build_object(
                'name', concat(a.first_name, ' ', a.last_name),
                'email', a.email,
                'locale', a.locale,
                'invoice', jsonb_build_object(
                    'invoice_id', i.invoice_id,
                    'ts_created', to_char(i.ts_created at time zone _timezone, 'DD/MM/YYYY'),
                    'invoice_type', i.invoice_type,
                    'invoice_year', i.invoice_year,
                    'invoice_month', i.invoice_month,
                    'payout_status', null,
                    'invoice_number', i.invoice_number
                ),
                'order', jsonb_build_object(
                    'is_afterpay_requested', b.is_afterpay_requested,
                    'total_paid', o.service_fee_total,
                    'order_total_vat_excl', o.order_total_vat_excl,
                    'recipient', jsonb_build_object(
                        'full_name', concat(a.first_name, ' ', a.last_name),
                        'company_name', org.organisation_name,
                        'address', g.address,
                        'company_coc_number', org.coc,
                        'company_vat_number', org.vat_number
                    ),
                    'vendor', '{}'::jsonb,
                    'booking', jsonb_build_object(
                        'booking_id', b.booking_id,
                        'venue_name', v.venue_name,
                        'space_name', s.space_name,
                        'booking_date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY'),
                        'booking_start', to_char(b.booking_start at time zone _timezone, 'HH24:MI'),
                        'booking_end', to_char(b.booking_end at time zone _timezone, 'HH24:MI')
                    ),
                    'service_fee', o.service_fee,
                    'service_fee_vat', o.service_fee_vat,
                    'service_fee_total', o.service_fee_total
                ),
                'vat_breakdown', jsonb_build_object(
                    'vat_21', json_build_object(
                        'vat_total', o.service_fee_vat,
                        'vat_rate', 21
                    ),
                    'vat_9', json_build_object(
                        'vat_total', 0,
                        'vat_rate', 9
                    )
                ),
                'coupon', (b.booking_meta -> 'coupon')::jsonb
            )
    from    account a
    join    account_organisation_role aor on a.account_id = aor.account_id
    join    organisation org on aor.organisation_id = org.organisation_id
    join    "role" r on aor.role_id = r.role_id
    join    geo g on g.geo_id = org.coc_geo_id
    join    booking b on org.organisation_id = b.organisation_id
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    join    "order" o on b.booking_id = o.booking_id
    join    invoice i on o.order_id = i.order_id and i.invoice_type = 'INVOICE'::invoicetypes
    where   b.is_afterpay_requested is true
    and     r.role_type = 'OWNER'::roletype
    and     b.booking_id = NEW.booking_id
    and     b.booking_status = 'PASSED'::bookingstatuses
    and     not exists (
                select  1
                from    task_queue tq2
                where   tq2.event_name = 'payment_invoice'
                and     tq2.payload -> 'invoice' ->> 'invoice_type' = 'INVOICE'
                and     tq2.payload -> 'order' -> 'booking' ->> 'booking_id' = b.booking_id::text
            );

    return null;
end
$$
language PLPGSQL;

create trigger trigger_post_payment_invoice_for_vendor
    after update of booking_status on booking
    for each row
    when (NEW.booking_status = 'PASSED'::bookingstatuses and OLD.booking_status <> 'PASSED'::bookingstatuses)
    execute procedure send_post_payment_invoice_emails();

-- migrate:down

drop trigger trigger_post_payment_invoice_for_vendor on booking;

drop function if exists send_post_payment_invoice_emails;

drop trigger trigger_organisation_rating_changed on organisation_reliability_rating;

drop function inform_organisation_rating_changed;

drop function send_payment_overdue_emails;

drop trigger trigger_send_booking_request_created_emails on "order";
drop function send_booking_request_created_emails;

drop trigger trigger_send_booking_cancelled_emails on "order";
drop function send_booking_cancelled_emails;

drop trigger trigger_send_booking_request_approved_email on "order";
drop function send_booking_request_approved_email;

drop trigger trigger_send_booking_request_declined_email on booking;
drop function send_booking_request_declined_email;

drop trigger trigger_send_booking_expired_emails on "order";
drop function send_booking_expired_emails;

drop trigger trigger_send_first_organisation_created_email on account_organisation_role;
drop function send_first_organisation_created_email;

drop trigger trigger_send_order_paid_emails on "order";
drop function send_order_paid_emails;

drop trigger trigger_send_payout_emails on payout_result_audit;
drop function send_payout_emails;
