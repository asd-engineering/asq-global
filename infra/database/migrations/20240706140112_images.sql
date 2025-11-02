-- migrate:up

alter table image add column image_url varchar(255);

update  image i
set     image_url = i.image_meta ->> 'url'
where   i.image_meta is not null;

drop view if exists search_data;

create or replace view search_data as
    select  distinct on (space_id)
            s.space_id
    ,       s.space_name
    ,       s.venue_id
    ,       round(
                (s.half_day_price * (100 + o.vat_rate::int4) / 100
                +
                (s.half_day_price * o.service_fee::int4 / 100) * 1.21)::numeric
                , 2
            ) as half_day_price -- VAT & service fee included
    ,       s.space_booking_type
    ,       s.space_url
    ,       s.min_guests
    ,       s.max_guests
    ,       (
                select  array_to_json(array_agg(i_.image))
                from    (
                            select  i.image_url as "image"
                            from    image as i
                            where   i.entity_type = 'SPACE'::imageentitytypes
                            and     i.entity_id = s.space_id
                            order by i."order"
                ) as i_
            )::jsonb as images
    ,       (
                select  array_to_json(array_agg(sc_.category_id))
                from    (
                            select  sc.category_id
                            from    space_category as sc
                            where   s.space_id = sc.space_id
                ) as sc_
            )::jsonb as activities
    ,       (
                select  array_to_json(array_agg(svs_.system_service_id))
                from    (
                            select  vs.system_service_id
                            from    venue_service as vs
                            join    system_service ss using(system_service_id)
                            where   s.venue_id = vs.venue_id
                ) as svs_
            )::jsonb as facilities
    ,       (
                select  array_to_json(array_agg(feature_id))
                from    (
                            select  feature_id, space_id
                            from    venue_feature vf
                            join    "space" s on s.venue_id = vf.venue_id
                            union
                            select  feature_id, space_id
                            from    space_feature
                ) vsf
                where   vsf.space_id = s.space_id
            )::jsonb as features
    ,       (
                select  array_to_json(array_agg(c_.configuration_id))
                from    (
                            select  sc.configuration_id
                            from    space_configuration as sc
                            where   s.space_id = sc.space_id
                ) as c_
            )::jsonb as configurations
    ,       s.booking_limit
    ,       g.geo_id
    ,       g.city as city_name
    ,       g.region as region_name  -- added region_name
    ,       g.geom
    ,       s.book_before_min_th
    ,       s.book_before_max_th
    ,       s.internal_name
    ,       s.space_size
    ,       s.is_afterpay_allowed
    ,       c.slug as space_collection_slug
    ,       v.venue_type
    ,       v.venue_name
    ,       case when (st.space_id is not null) then true else false end as is_highlighted
    ,       s.ts_created
    from    "space" s
    join    venue v on v.venue_id = s.venue_id
    join    organisation o on v.organisation_id = o.organisation_id
    left join rel_organisation_collection roc on o.organisation_id = roc.organisation_id
    left join collection c on roc.collection_id = c.collection_id
    join    geo g on g.geo_id = v.geo_id
    left join space_top st on s.space_id = st.space_id
    where   s.is_active is true and v.is_active
;

alter table image drop column label_id;
alter table image drop column image_meta;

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
        'avatar_link', i.image_url,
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
    group by a.chat_user_id, a.account_id, a.first_name, a.last_name, i.image_url
    limit 1;

    if event_name is not null then
        perform pg_notify(event_name::text, payload::text);
    end if;

    return NEW;
end;
$$
language 'plpgsql';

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
                    ,   'space_image_url', i.image_url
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
                select  i.image_url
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
                o.order_total, i.image_url, vendor.first_name, vendor.last_name, vendor.email,
                vendor.phone, org.organisation_name, o.order_state, b.cancellation_reason;

    return null;
end
$$
language PLPGSQL;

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
                    ,   'space_image', i.image_url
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
                v.contact_name, v.contact_phone, s.wifi_name, s.wifi_code, i.image_url,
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
                    ,   'space_image', i.image_url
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
                v.contact_name, v.contact_phone, s.wifi_name, s.wifi_code, i.image_url,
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
                    ,   'space_image', i.image_url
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
                v.contact_name, v.contact_phone, s.wifi_name, s.wifi_code, i.image_url,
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
                        'space_image', i.image_url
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
    group by    a.locale, a.first_name, a.email, s.internal_name, s.space_url, g.address, i.image_url, b.booking_id,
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

-- migrate:down

alter table image add column image_meta jsonb;

update  image i
set     image_meta = jsonb_build_object(
            'url', i.image_url
        )
where   i.image_url is not null;

alter table image drop column image_url;

drop view if exists search_data;

create or replace view search_data as
    select  distinct on (space_id)
            s.space_id
    ,       s.space_name
    ,       s.venue_id
    ,       round(
                (s.half_day_price * (100 + o.vat_rate::int4) / 100
                +
                (s.half_day_price * o.service_fee::int4 / 100) * 1.21)::numeric
                , 2
            ) as half_day_price -- VAT & service fee included
    ,       s.space_booking_type
    ,       s.space_url
    ,       s.min_guests
    ,       s.max_guests
    ,       (
                select  array_to_json(array_agg(i_.image))
                from    (
                            select  i.image_meta -> 'url' as "image"
                            from    image as i
                            where   i.entity_type = 'SPACE'::imageentitytypes
                            and     i.entity_id = s.space_id
                            and     i.label_id = 1
                            order by i."order"
                ) as i_
            )::jsonb as images
    ,       (
                select  array_to_json(array_agg(sc_.category_id))
                from    (
                            select  sc.category_id
                            from    space_category as sc
                            where   s.space_id = sc.space_id
                ) as sc_
            )::jsonb as activities
    ,       (
                select  array_to_json(array_agg(svs_.system_service_id))
                from    (
                            select  vs.system_service_id
                            from    venue_service as vs
                            join    system_service ss using(system_service_id)
                            where   s.venue_id = vs.venue_id
                ) as svs_
            )::jsonb as facilities
    ,       (
                select  array_to_json(array_agg(feature_id))
                from    (
                            select  feature_id, space_id
                            from    venue_feature vf
                            join    "space" s on s.venue_id = vf.venue_id
                            union
                            select  feature_id, space_id
                            from    space_feature
                ) vsf
                where   vsf.space_id = s.space_id
            )::jsonb as features
    ,       (
                select  array_to_json(array_agg(c_.configuration_id))
                from    (
                            select  sc.configuration_id
                            from    space_configuration as sc
                            where   s.space_id = sc.space_id
                ) as c_
            )::jsonb as configurations
    ,       s.booking_limit
    ,       g.geo_id
    ,       g.city as city_name
    ,       g.region as region_name  -- added region_name
    ,       g.geom
    ,       s.book_before_min_th
    ,       s.book_before_max_th
    ,       s.internal_name
    ,       s.space_size
    ,       s.is_afterpay_allowed
    ,       c.slug as space_collection_slug
    ,       v.venue_type
    ,       v.venue_name
    ,       case when (st.space_id is not null) then true else false end as is_highlighted
    ,       s.ts_created
    from    "space" s
    join    venue v on v.venue_id = s.venue_id
    join    organisation o on v.organisation_id = o.organisation_id
    left join rel_organisation_collection roc on o.organisation_id = roc.organisation_id
    left join collection c on roc.collection_id = c.collection_id
    join    geo g on g.geo_id = v.geo_id
    left join space_top st on s.space_id = st.space_id
    where   s.is_active is true and v.is_active;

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


