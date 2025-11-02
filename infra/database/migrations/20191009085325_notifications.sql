-- migrate:up
set search_path to asq,public;

-- Direct booking created notification
create or replace function notify_direct_booking_created()
returns trigger as $$
begin
    -- Notification for the organisation members about reservation creation
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status
    )
    select  a.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       o.organisation_id
    ,       b.booking_id
    ,       'direct_booking_created'::eventnames
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    from    booking b
    join    organisation o on b.organisation_id = o.organisation_id
    join    account_organisation_role aor on o.organisation_id = aor.organisation_id
    join    account a on a.account_id = aor.account_id
    join    "space" s on b.space_id = s.space_id
    join    venue v on v.venue_id = s.venue_id
    where   b.booking_id = NEW.booking_id
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

-- Booking request declined
create or replace function notify_booking_request_declined()
returns trigger as $$
declare
    _organisation_id int;
    _venue_id int;
    _space_id int;
    _booker_id int;
    _vendor_id int;
    is_change_request boolean default false;
    notification_event_name eventnames;
    action_event_name eventnames;
    original_booking_id int;
begin
    -- define booker ID
    select  a.account_id
    into    _booker_id
    from    booking b
    join    rel_booking_account rba on b.booking_id = rba.booking_id
            and rba.relation_type = 'booker'::bookingaccountrelationtypes
    join    account a on rba.account_id = a.account_id
    where   b.booking_id = NEW.booking_id;

    -- define vendor ID
    select  a.account_id
    into    _vendor_id
    from    booking b
    join    organisation o on b.organisation_id = o.organisation_id
    join    account_organisation_role aor on o.organisation_id = aor.organisation_id
    join    "role" r on aor.role_id = r.role_id
    join    account a on a.account_id = aor.account_id
    where   b.booking_id = NEW.booking_id
    and     r.role_type = 'OWNER'::roletype;

    -- define organisation, venue and space IDs
    select  o.organisation_id, s.venue_id, s.space_id
    into    _organisation_id, _venue_id, _space_id
    from    booking b
    join    organisation o on b.organisation_id = o.organisation_id
    join    venue v on o.organisation_id = v.organisation_id
    join    "space" s on v.venue_id = s.venue_id
    where   b.booking_id = NEW.booking_id and s.space_id = b.space_id;

    -- define if the declined booking is a change request
    select  OLD.is_on_change_mode is true
    into    is_change_request
    from    booking b
    where   b.booking_id = NEW.booking_id
    and     b.origin_id is not null;

    if is_change_request then
        notification_event_name := 'change_request_declined'::eventnames;
        action_event_name := 'change_request_created_for_host'::eventnames;
        original_booking_id = get_original_booking_id(NEW.booking_id);
    else
        notification_event_name := 'booking_request_declined'::eventnames;
        action_event_name := 'booking_request_created_for_host'::eventnames;
    end if;

    -- Set action card as expired for all organisation members
    update  event_notification en
    set     event_status = 'PERFORMED'
    ,       is_read = true
    ,       is_deleted = true
    ,       ts_updated = now()
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.organisation_id = _organisation_id
            )
    and     en.booking_id = NEW.booking_id
    and     en.event_name = action_event_name;

    -- insert `event_notification` notification records for vendor and booker
    if _vendor_id is not null and _booker_id is not null then
        insert into event_notification(
            account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status
        )
        values (
            _vendor_id
        ,   _venue_id
        ,   _space_id
        ,   NEW.organisation_id
        ,   case when is_change_request then original_booking_id else NEW.booking_id end
        ,   notification_event_name
        ,   'NOTIFICATION'::eventtypes
        ,   'EXPIRED'::eventstatuses
        ),
        (
            _booker_id
        ,   _venue_id
        ,   _space_id
        ,   null
        ,   case when is_change_request then original_booking_id else NEW.booking_id end
        ,   notification_event_name
        ,   'NOTIFICATION'::eventtypes
        ,   'EXPIRED'::eventstatuses
        )
        on conflict do nothing;
    end if;

    return null;
end
$$
language PLPGSQL;

-- Order paid notification
create or replace function notify_order_paid()
returns trigger as $$
declare
    _event_name varchar;
    _organisation_id int;
    _venue_id int;
    _space_id int;
    _booker_id int;
begin
    -- define organisation, venue and space IDs
    select  org.organisation_id, v.venue_id, s.space_id, a.account_id
    into    _organisation_id, _venue_id, _space_id, _booker_id
    from    "order" o
    join    booking b on b.booking_id = o.booking_id
    join    organisation org on b.organisation_id = org.organisation_id
    join    "space" s on s.space_id = b.space_id
    join    venue v on s.venue_id = v.venue_id
    join    rel_booking_account rba on b.booking_id = rba.booking_id
    and     rba.relation_type = 'booker'::bookingaccountrelationtypes
    join    account a on a.account_id = rba.account_id
    where   o.order_id = NEW.order_id;

    -- offer and non-offer bookings distribution
    if (select booking_type from booking where booking_id = NEW.booking_id) = 'OFFER' then
        select 'offer_accepted' into _event_name;
        -- TODO Add notification offer_accepted by customer
    else
        select 'order_paid' into _event_name;

        -- Change unpaid action to PERFORMED for booker and payer
        update  event_notification en
        set     event_status = 'PERFORMED'
        ,       is_deleted = true
        ,       ts_updated = now()
        from    booking b
        join    "order" o on b.booking_id = o.booking_id
        join    rel_booking_account r on b.booking_id = r.booking_id
        where   o.order_id = NEW.order_id
        and     en.account_id = r.account_id
        and     en.booking_id = NEW.booking_id
        and     en.event_name = 'booking_unpaid'::eventnames;

        -- Change unpaid action to PERFORMED for team members (is case of the post payment)
        update  event_notification en
        set     event_status = 'PERFORMED'
        ,       is_deleted = true
        ,       ts_updated = now()
        from    booking b
        join    "order" o on b.booking_id = o.booking_id
        join    organisation org on b.organisation_id = org.organisation_id
        join    account_organisation_role aor on org.organisation_id = aor.organisation_id
        join    account a on aor.account_id = a.account_id
        where   o.order_id = NEW.order_id
        and     en.account_id = a.account_id
        and     en.booking_id = NEW.booking_id
        and     en.event_name = 'booking_unpaid'::eventnames;
    end if;

    -- insert `event_notification` records for guest user(s) (booker and payer), except post payments
    -- and prospect booking requests
    insert into event_notification(
        account_id, venue_id, space_id, booking_id, event_name, event_type, event_status
    )
    select  a.account_id
    ,       _venue_id
    ,       _space_id
    ,       NEW.booking_id
    ,       _event_name::eventnames
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    from    account a
    join    rel_booking_account rba on a.account_id = rba.account_id
    join    booking b on rba.booking_id = b.booking_id
    join    "order" o on b.booking_id = o.booking_id
    where   o.booking_id = NEW.booking_id
    and     not b.is_afterpay_requested
    and     (b.booking_meta ->> 'is_prospect_booking')::boolean is not true
    on conflict do nothing;

    -- insert `event_notification` records for organisation members (owner and team members)
    -- skip if the booking is prospect
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status
    )
    select  a.account_id
    ,       _venue_id
    ,       _space_id
    ,       org.organisation_id
    ,       NEW.booking_id
    ,       _event_name::eventnames
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    from    account a
    join    account_organisation_role aor on a.account_id = aor.account_id
    join    organisation org on aor.organisation_id = org.organisation_id
    join    booking b on org.organisation_id = b.organisation_id
    join    "space" s on b.space_id = s.space_id
    join    "order" o on b.booking_id = o.booking_id
    where   o.booking_id = NEW.booking_id
    and     (b.booking_meta ->> 'is_prospect_booking')::boolean is not true
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

-- Booking expired notification
create or replace function notify_booking_expired()
returns trigger as $$
declare
    guest_event_name eventnames;
    host_event_name eventnames;
    _venue_id int;
    _space_id int;
    _organisation_id int;
    _booker_id int;
    _vendor_id int;
    is_change_request boolean default false;
    original_booking_id int;
begin
    -- define booker ID
    select  a.account_id
    into    _booker_id
    from    booking b
    join    rel_booking_account rba on b.booking_id = rba.booking_id
            and rba.relation_type = 'booker'::bookingaccountrelationtypes
    join    account a on rba.account_id = a.account_id
    where   b.booking_id = NEW.booking_id;

    -- define vendor ID
    select  a.account_id
    into    _vendor_id
    from    booking b
    join    organisation o on b.organisation_id = o.organisation_id
    join    account_organisation_role aor on o.organisation_id = aor.organisation_id
    join    "role" r on aor.role_id = r.role_id
    join    account a on a.account_id = aor.account_id
    where   b.booking_id = NEW.booking_id and r.role_type = 'OWNER'::roletype;

    -- define organisation, venue and space IDs
    select  o.organisation_id, v.venue_id, s.space_id
    into    _organisation_id, _venue_id, _space_id
    from    booking b
    join    organisation o on b.organisation_id = o.organisation_id
    join    venue v on o.organisation_id = v.organisation_id
    join    "space" s on v.venue_id = s.venue_id
    where   b.booking_id = NEW.booking_id and s.space_id = b.space_id;

    -- define if the expired order was a change request
    select  OLD.is_on_change_mode is true and NEW.is_on_change_mode is false
    into    is_change_request;

    if (NEW.order_state = 'EXPIRED'::orderstates and OLD.order_state = 'HOST_APPROVAL'::orderstates) then
        -- booking request expired (host didn't reply)
        host_event_name := 'booking_request_expired_for_host'::eventnames;
        guest_event_name := 'booking_request_expired_for_customer'::eventnames;
    else
        -- direct booking expired (customer didn't pay)
        host_event_name := 'booking_expired'::eventnames;
        guest_event_name := 'booking_expired'::eventnames;
    end if;

    if is_change_request then
        host_event_name := 'change_request_expired_for_host'::eventnames;
        guest_event_name := 'change_request_expired_for_customer'::eventnames;
        original_booking_id = get_original_booking_id(NEW.booking_id);
    end if;

    -- The booking request creation action card must be set to expired for all the organisation accounts
    update  event_notification en
    set     event_status = 'EXPIRED'::eventstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.organisation_id = _organisation_id
            )
    and     en.booking_id = NEW.booking_id
    and     en.event_name = 'booking_request_created_for_host'::eventnames;

    -- The change request creation action card must be set to expired for all the organisation accounts
    update  event_notification en
    set     event_status = 'EXPIRED'::eventstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.organisation_id = _organisation_id
            )
    and     en.booking_id = NEW.booking_id
    and     en.event_name = 'change_request_created_for_host'::eventnames;

    -- For the booker the booking unpaid action card must be set to expired
    update  event_notification en
    set     event_status = 'EXPIRED'::eventstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    where   en.account_id = _booker_id
    and     en.booking_id = NEW.booking_id
    and     en.event_name = 'booking_unpaid'::eventnames;

    -- insert `event_notification` records for the organisation members
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status,
        is_deleted
    )
    select  a.account_id
    ,       _venue_id
    ,       _space_id
    ,       _organisation_id
    ,       case when is_change_request then original_booking_id else b.booking_id end
    ,       host_event_name
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    ,       b.is_deleted
    from    "order" o
    join    booking b on o.booking_id = b.booking_id
    join    organisation org on b.organisation_id = org.organisation_id
    join    account_organisation_role aor on org.organisation_id = aor.organisation_id
    join    account a on aor.account_id = a.account_id
    where   o.order_id = NEW.order_id
    on conflict do nothing;

    -- insert `event_notification` record for the booker
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status,
        is_deleted
    )
    select  _booker_id
    ,       _venue_id
    ,       _space_id
    ,       null
    ,       case when is_change_request then original_booking_id else b.booking_id end
    ,       guest_event_name
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    ,       b.is_deleted
    from    "order" o
    join    booking b on o.booking_id = b.booking_id
    where   o.order_id = NEW.order_id
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create or replace function notify_booking_cancelled_by_customer()
returns trigger as $$
declare
    is_unpaid_booking_request boolean;
    is_change_request boolean default false;
    _organisation_id int;
    original_booking_id int;
    event_name eventnames;
begin
    -- define organisation ID
    select  o.organisation_id
    into    _organisation_id
    from    booking b
    join    organisation o on b.organisation_id = o.organisation_id
    join    venue v on o.organisation_id = v.organisation_id
    join    "space" s on v.venue_id = s.venue_id
    where   b.booking_id = NEW.booking_id and s.space_id = b.space_id;

    -- define if the booking is unpaid booking request
    select  case when b.booking_type = 'REQUEST'::bookingtypes
            and OLD.order_state in ('HOST_APPROVAL'::orderstates, 'PAYMENT_PENDING'::orderstates) then true
            and OLD.order_status != 'PAID'::orderstatuses
            else false end
    into    is_unpaid_booking_request
    from    booking b
    where   b.booking_id = NEW.booking_id;

    -- define if the booking was a change request
    select  OLD.is_on_change_mode is true and NEW.is_on_change_mode is false
    into    is_change_request;

    -- unpaid booking request is cancelled
    if (is_unpaid_booking_request is true and NEW.order_status = 'CANCELLED'::orderstatuses) then
        event_name := 'booking_request_cancelled'::eventnames;
    -- if the guest has cancelled the paid booking within the cancellation deadline
    elsif (now() <= NEW.ts_order_cancellation_dl and NEW.order_status = 'REFUNDED'::orderstatuses) then
        event_name := 'booking_cancelled_by_customer_with_refund'::eventnames;
    else
        -- if the guest has cancelled the paid booking outside the cancellation deadline
        event_name := 'booking_cancelled_by_customer'::eventnames;
    end if;

    if is_change_request then
        event_name := 'change_request_cancelled_by_customer'::eventnames;
        original_booking_id = get_original_booking_id(NEW.booking_id);
    end if;

    -- insert `event_notification` records for the organisation members
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status, is_deleted
    )
    select  a.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       org.organisation_id
    ,       case when is_change_request then original_booking_id else b.booking_id end
    ,       event_name
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    ,       b.is_deleted
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    join    organisation org on v.organisation_id = org.organisation_id
    join    account_organisation_role aor on org.organisation_id = aor.organisation_id
    join    account a on aor.account_id = a.account_id
    where   o.order_id = NEW.order_id
    on conflict do nothing;

    -- Set the booking unpaid action card status to expired for the booker and the payer
    update  event_notification en
    set     is_deleted = true
    ,       event_status = 'EXPIRED'::eventstatuses
    ,       ts_updated = now()
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    rel_booking_account r on a.account_id = r.account_id
                join    booking b on r.booking_id = b.booking_id
                where   b.booking_id = NEW.booking_id
            )
    and     en.booking_id = NEW.booking_id
    and     en.event_name = 'booking_unpaid'::eventnames;

    -- Set the booking request action card status to expired for the vendor and team members
    update  event_notification en
    set     event_status = 'EXPIRED'::eventstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.organisation_id = _organisation_id
            )
    and     en.booking_id = NEW.booking_id
    and     en.event_name = 'booking_request_created_for_host'::eventnames;

    -- Set the change request action card status to expired for the vendor and team members
    update  event_notification en
    set     event_status = 'EXPIRED'::eventstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    from    booking b
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.organisation_id = _organisation_id
            )
    and     en.booking_id = b.booking_id
    and     b.booking_id = NEW.booking_id
    and     en.event_name = 'change_request_created_for_host'::eventnames;

    -- Set the booking unpaid action card status to expired for the vendor and team members
    update  event_notification en
    set     event_status = 'EXPIRED'::eventstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.organisation_id = _organisation_id
            )
    and     en.booking_id = NEW.booking_id
    and     en.event_name = 'booking_unpaid'::eventnames
    and     en.event_type = 'ACTION'::eventtypes;

    return null;
end
$$
language PLPGSQL;

create or replace function notify_booking_cancelled_by_host()
returns trigger as $$
declare
    _organisation_id int;
    _venue_id int;
    _space_id int;
    is_change_request boolean default false;
    original_booking_id int;
    event_name eventnames;
begin
    -- define organisation, venue and space IDs
    select  o.organisation_id, v.venue_id, s.space_id
    into    _organisation_id, _venue_id, _space_id
    from    booking b
    join    organisation o on b.organisation_id = o.organisation_id
    join    venue v on o.organisation_id = v.organisation_id
    join    "space" s on v.venue_id = s.venue_id
    where   b.booking_id = NEW.booking_id and s.space_id = b.space_id;

    -- define if the booking was a change request
    select  OLD.is_on_change_mode is true and NEW.is_on_change_mode is false
    into    is_change_request;

    if is_change_request then
        event_name := 'change_request_cancelled_by_host'::eventnames;
        original_booking_id = get_original_booking_id(NEW.booking_id);
    else
        event_name := 'booking_cancelled_by_host'::eventnames;
    end if;

    -- insert `event_notification` records for the booker and payer (Booking cancelled notification)
    insert into event_notification(
        account_id, venue_id, space_id, booking_id, event_name, event_type, event_status, is_deleted
    )
    select  a.account_id
    ,       _venue_id
    ,       _space_id
    ,       case when is_change_request then original_booking_id else b.booking_id end
    ,       event_name
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    ,       NEW.is_deleted
    from    account a
    join    rel_booking_account rba on a.account_id = rba.account_id
    join    booking b on rba.booking_id = b.booking_id
    join    "order" o on b.booking_id = o.booking_id
    where   o.order_id = NEW.order_id
    on conflict do nothing;

    -- Set the booking unpaid action card status to expired for the booker and the payer
    update  event_notification en
    set     is_deleted = true
    ,       event_status = 'EXPIRED'::eventstatuses
    ,       ts_updated = now()
    from booking b
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    rel_booking_account r on a.account_id = r.account_id
                join    booking b2 on r.booking_id = b.booking_id
                where   b2.booking_id = b.booking_id
            )
    and     en.booking_id = b.booking_id
    and     b.booking_id = NEW.booking_id
    and     en.event_name = 'booking_unpaid'::eventnames;

    -- Set the booking request action card status to expired for the vendor and team members
    update  event_notification en
    set     event_status = 'EXPIRED'::eventstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    from    booking b
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.organisation_id = _organisation_id
            )
    and     en.booking_id = b.booking_id
    and     b.booking_id = NEW.booking_id
    and     en.event_name = 'booking_request_created_for_host'::eventnames;

    -- Set the change request action card status to expired for the vendor and team members
    update  event_notification en
    set     event_status = 'EXPIRED'::eventstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    from    booking b
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.organisation_id = _organisation_id
            )
    and     en.booking_id = b.booking_id
    and     b.booking_id = NEW.booking_id
    and     en.event_name = 'change_request_created_for_host'::eventnames;

    -- Set the booking unpaid action card status to expired for the vendor and team members
    update  event_notification en
    set     event_status = 'EXPIRED'::eventstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    from    booking b
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                where   aor.organisation_id = _organisation_id
            )
    and     en.booking_id = b.booking_id
    and     b.booking_id = NEW.booking_id
    and     en.event_name = 'booking_unpaid'::eventnames
    and     en.event_type = 'ACTION'::eventtypes;

    return null;
end
$$
language PLPGSQL;

-- Booking refunded notification
create or replace function notify_booking_refunded()
returns trigger as $$
begin
    -- insert `event_notification` record for booker and payer
    insert into event_notification(
        account_id, venue_id, space_id, booking_id, event_name, event_type, event_status, is_deleted
    )
    select  a.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       b.booking_id
    ,       'booking_refunded'::eventnames
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    ,       NEW.is_deleted
    from    account a
    join    rel_booking_account rba on a.account_id = rba.account_id
    join    booking b on rba.booking_id = b.booking_id
    join    "order" o on b.booking_id = o.booking_id
    join    "space" s on b.space_id = s.space_id
    join    venue v on v.venue_id = s.venue_id
    where   o.order_id = NEW.order_id
    and     not b.is_afterpay_requested
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

-- Booking unpaid notification
create or replace function notify_booking_unpaid()
returns trigger as $$
begin
    -- insert `booking_unpaid` action for booker
    -- (only in case when it's not the post payment booking or prospect request)
    insert into event_notification(account_id, venue_id, space_id, booking_id, event_name, event_type, event_status)
    select  booker.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       b.booking_id
    ,       'booking_unpaid'::eventnames
    ,       'ACTION'::eventtypes
    ,       'ACTIVE'::eventstatuses
    from    account booker
    join    rel_booking_account rba on booker.account_id = rba.account_id
            and rba.relation_type = 'booker'::bookingaccountrelationtypes
    join    booking b on rba.booking_id = b.booking_id
    join    "order" o on b.booking_id = o.booking_id
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    where   o.order_id = NEW.order_id
    and     not b.is_afterpay_requested
    and     (b.booking_meta ->> 'is_prospect_booking')::boolean is not true
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create or replace function notify_booking_request_created()
returns trigger as $$
declare is_change_request boolean default false;
declare event_name eventnames;
begin
    -- define if the inserted booking is a change request
    select  b.is_on_change_mode
    into    is_change_request
    from    "order" o
    join    booking b on b.booking_id = o.booking_id
    where   o.order_id = NEW.order_id
    and     b.origin_id is not null;

    if is_change_request then
        event_name := 'change_request_created_for_host'::eventnames;
    else
        event_name := 'booking_request_created_for_host'::eventnames;
    end if;

    -- insert `event_notification` records for the organisation members
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status
    )
    select  a.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       org.organisation_id
    ,       b.booking_id
    ,       event_name
    ,       'ACTION'::eventtypes
    ,       'ACTIVE'::eventstatuses
    from    account a
    join    account_organisation_role aor on a.account_id = aor.account_id
    join    organisation org on aor.organisation_id = org.organisation_id
    join    booking b on org.organisation_id = b.organisation_id
    join    "order" o on b.booking_id = o.booking_id
    join    venue v on org.organisation_id = v.organisation_id
    join    "space" s on v.venue_id = s.venue_id and s.space_id = b.space_id
    where   o.order_id = NEW.order_id
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

-- Soft delete ACTION booking_unpaid (expired time for payment)
create or replace function notify_change_event_type_expired()
returns trigger as $$
declare
    _booker_id int;
    _payer_id int;
begin
    -- define booker and payer IDs
    select  booker.account_id, payer.account_id
    into    _booker_id, _payer_id
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    join    rel_booking_account rba on b.booking_id = rba.booking_id
            and rba.relation_type = 'booker'::bookingaccountrelationtypes
    join    account as booker on rba.account_id = booker.account_id
    left join rel_booking_account rba2 on rba2.booking_id = b.booking_id
    left join account as payer on rba2.account_id = payer.account_id
            and rba2.relation_type = 'payer'::bookingaccountrelationtypes
    where   o.order_id = NEW.order_id;

    update  event_notification en
    set     is_deleted = true
    ,       event_status = 'EXPIRED'
    ,       ts_updated = now()
    where   en.account_id = _booker_id
    and     en.booking_id = NEW.booking_id
    and     en.event_name = 'booking_unpaid'::eventnames;

    if _payer_id is not null then
        update  event_notification en
        set     is_deleted = true
        ,       event_status = 'EXPIRED'
        ,       ts_updated = now()
        where   en.account_id = _payer_id
        and     en.booking_id = NEW.booking_id
        and     en.event_name = 'booking_unpaid'::eventnames;
    end if;

    return null;
end
$$
language PLPGSQL;

-- Send SMS message to the administration for every payout failure
-- or send email with the credit note to the vendor for every payout success
create or replace function send_payout_notification()
returns trigger as $$
declare
    vat_9_total decimal;
    vat_9_tax_total decimal;
    vat_21_total decimal;
    vat_21_tax_total decimal;
    _timezone text;
begin
    select get_timezone() into _timezone;

    -- insert task_queue for the admins
    insert into task_queue(event_name, payload)
    select  'payout_failure'
    ,       json_build_object(
                'locale', lower(a.locale),
                'phone', a.phone,
                'order_id', p.order_id,
                'payout_status', pr.payout_status
            )
    from    account a
    join    payout_result pr on NEW.payout_result_id = pr.payout_result_id
    join    payout p on p.payout_id = pr.payout_id
    where   a.is_admin is true and a.phone is not null
    and     pr.is_completed is false
    and     pr.payout_status::text != 'COMPLETED';

    update  payout_result_audit pra
    set     is_sent = true
    where   pra.payout_result_id = NEW.payout_result_id;

    -- get the sum of all order item totals and VAT where the rate is 9%
    select      round(sum(oi.order_item_price * oi.quantity), 2) as items
    ,           round(sum(oi.order_item_price * oi.quantity) * 0.09, 2) as vat
    into        vat_9_total
    ,           vat_9_tax_total
    from        payout_result pr
    join        payout p on pr.payout_id = p.payout_id
    join        "order" o on p.order_id = o.order_id
    join        order_item oi on o.order_id = oi.order_id
    where       pr.payout_result_id = NEW.payout_result_id
    and         pr.is_completed is true
    and         pr.payout_status::text = 'COMPLETED'
    and         oi.vat_rate = 9;

    -- get the sum of all order item totals and VAT where the rate is 21%
    select      round(sum(oi.order_item_price * oi.quantity), 2) as items
    ,           round(sum(oi.order_item_price * oi.quantity) * 0.21, 2) as vat
    into        vat_21_total
    ,           vat_21_tax_total
    from        payout_result pr
    join        payout p on pr.payout_id = p.payout_id
    join        "order" o on p.order_id = o.order_id
    join        order_item oi on o.order_id = oi.order_id
    where       pr.payout_result_id = NEW.payout_result_id
    and         pr.is_completed is true
    and         pr.payout_status::text = 'COMPLETED'
    and         oi.vat_rate = 21;

    -- insert task_queue for the host (successful payout) - financial email
    insert into task_queue(event_name, payload)
    select  'payout_credit_note'
    ,       json_build_object(
                'locale', lower(a.locale),
                'name', a.first_name,
                'email', o.finance_email,  -- recipient financial email address
                'payout_amount', round(p.payout_amount, 2),
                'recipient_name', p.iban_name,
                'recipient_address', g.address,  -- recipient financial address
                'recipient_coc_number', o.coc,
                'recipient_vat_number', o.vat_number,
                'recipient_iban_number', p.iban_number,
                'booking_id', b.booking_id,
                'booking_start', to_char(b.booking_start at time zone _timezone, 'HH24:MI'),
                'booking_end', to_char(b.booking_end at time zone _timezone, 'HH24:MI'),
                'booking_date', to_char(b.booking_start at time zone _timezone, 'DD-MM-YYYY'),
                'attendees', b.attendees,
                'venue_name', v.venue_name,
                'space_number', s.space_reference,
                'invoice_id', i.invoice_id,
                'invoice_ts_created', to_char(i.ts_created at time zone _timezone, 'DD/MM/YYYY'),
                'order', json_build_object(
                    'order_subtotal', round(o1.order_subtotal::decimal, 2)
                ),
                'order_items', array_to_json(
                    array_agg(
                        json_build_object(
                            'order_item_price', round(oi.order_item_price, 2),
                            'order_item_total_vat_excl', round(oi.order_item_price, 2),
                            'vat_rate', oi.vat_rate,
                            'quantity', oi.quantity,
                            'order_item_type', oi.order_item_type,
                            'space_name', case when oi.order_item_type = 'SPACE' then s.space_reference end,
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
                )
            )
    from    organisation o
    join    geo g on o.finance_geo_id = g.geo_id
    join    booking b on o.organisation_id = b.organisation_id
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    join    "order" o1 on b.booking_id = o1.booking_id
    join    order_item oi on b.booking_id = oi.booking_id
    join    account_organisation_role aor on o.organisation_id = aor.organisation_id
    join    "role" r on aor.role_id = r.role_id
    join    account a on aor.account_id = a.account_id
    join    payout p on p.order_id = o1.order_id
    join    payout_result pr on pr.payout_id = p.payout_id
    left join   invoice i on p.invoice_id = i.invoice_id
    where   pr.payout_result_id = NEW.payout_result_id
    and     pr.is_completed is true
    and     pr.payout_status::text = 'COMPLETED'
    and     r.role_type = 'OWNER'::roletype
    group by	a.locale, a.first_name, o.finance_email, p.payout_amount, p.iban_name, g.address, o.coc,
                o.vat_number, p.iban_number, b.booking_id, b.booking_start, b.booking_end, v.venue_name,
                s.space_reference, i.invoice_id, i.ts_created, o1.order_subtotal, b.attendees;

    update  payout_result_audit pra
    set     is_sent = true
    where   pra.payout_result_id = NEW.payout_result_id;

    return null;
end
$$
language PLPGSQL;

create or replace function create_team_member_invitation_event()
returns trigger as $$
begin
    -- insert team member invitation action event
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status
    )
        -- notification (action card) for a new team member
    select  NEW.account_id  -- team member ID
    ,   null
    ,   null
    ,   NEW.organisation_id
    ,   null
    ,   'team_membership_invitation'::eventnames
    ,   'ACTION'::eventtypes
    ,   'ACTIVE'::eventstatuses
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create or replace function perform_team_member_invitation_event()
returns trigger as $$
declare
    _organisation_id int4;
begin
    -- get team member organisation ID if exists
    select  o.organisation_id
    into    _organisation_id
    from    account a
    join    account_organisation_role aor on a.account_id = aor.account_id
    join    organisation o on aor.organisation_id = o.organisation_id
    join    "role" r on aor.role_id = r.role_id
    where   a.account_id = NEW.account_id
    and     r.role_type = 'VENUE_MANAGER'::roletype;

    if _organisation_id is not null then
        -- mark team member invitation action card event as performed
        update  event_notification en
        set     event_status = 'PERFORMED'::eventstatuses
        ,       is_deleted = true
        where   en.account_id = NEW.account_id
        and     en.event_name = 'team_membership_invitation'::eventnames
        and     en.event_status = 'ACTIVE'::eventstatuses
        and     en.organisation_id = _organisation_id;
    end if;

    return null;
end
$$
language PLPGSQL;

create or replace function notify_booking_passed()
returns trigger as $$
begin
    -- insert `booking_passed` notifications for booker (and payer)
    insert into event_notification(
        account_id, venue_id, space_id, booking_id, event_name, event_type, event_status
    )
    select  a.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       b.booking_id
    ,       'booking_passed'::eventnames
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    from    booking b
    join    rel_booking_account rba on b.booking_id = rba.booking_id
    join    account a on rba.account_id = a.account_id
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    where   b.booking_id = NEW.booking_id
    on conflict do nothing;

    -- insert `booking_passed` notifications for team members
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status
    )
    select  a.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       o.organisation_id
    ,       b.booking_id
    ,       'booking_passed'::eventnames
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    from    booking b
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    join    organisation o on b.organisation_id = o.organisation_id
    join    account_organisation_role aor on o.organisation_id = aor.organisation_id
    join    account a on aor.account_id = a.account_id
    where   b.booking_id = NEW.booking_id
    on conflict do nothing;

    -- insert 'booking_unpaid' action card for the organisation owner (for post payments only)
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, booking_id, event_name, event_type, event_status
    )
    select  a.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       o.organisation_id
    ,       b.booking_id
    ,       'booking_unpaid'::eventnames
    ,       'ACTION'::eventtypes
    ,       'ACTIVE'::eventstatuses
    from    booking b
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    join    organisation o on b.organisation_id = o.organisation_id
    join    account_organisation_role aor on o.organisation_id = aor.organisation_id
    join    account a on aor.account_id = a.account_id
    join    "role" r on aor.role_id = r.role_id
    where   b.booking_id = NEW.booking_id
    and     r.role_type = 'OWNER'::roletype
    and     b.is_afterpay_requested is true
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create or replace function notify_booking_request_approved()
returns trigger as $$
begin
    -- Mark booking request created and change request created actions as performed for all organisation accounts
    update  event_notification en
    set     event_status = 'PERFORMED'
    ,       is_deleted = true
    ,       ts_updated = now()
    where   en.account_id in (
                select  a.account_id
                from    account a
                join    account_organisation_role aor on a.account_id = aor.account_id
                join    organisation o on aor.organisation_id = o.organisation_id
                join    booking b on b.organisation_id = o.organisation_id
                where   b.booking_id = NEW.booking_id
            )
    and     en.booking_id = NEW.booking_id
    and     en.event_name in (
                'booking_request_created_for_host'::eventnames, 'change_request_created_for_host'::eventnames
            );

    -- insert `event_notification` record for booker
    insert into event_notification(
        account_id, venue_id, space_id, booking_id, event_name, event_type, event_status
    )
    select  a.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       b.booking_id
    ,       'booking_request_approved'::eventnames
    ,       'NOTIFICATION'::eventtypes
    ,       'EXPIRED'::eventstatuses
    from    booking b
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    join    rel_booking_account rba on b.booking_id = rba.booking_id
    and     rba.relation_type = 'booker'::bookingaccountrelationtypes
    join    account a on rba.account_id = a.account_id
    where   b.booking_id = NEW.booking_id
    on conflict do nothing;

    -- when the prospect booking is approved, restore the `space_activated` action card for the host
    insert into event_notification(
        account_id, venue_id, space_id, organisation_id, event_name, event_type, event_status
    )
    select  a.account_id
    ,       v.venue_id
    ,       s.space_id
    ,       o.organisation_id
    ,       'space_activated'::eventnames
    ,       'ACTION'::eventtypes
    ,       'ACTIVE'::eventstatuses
    from    account a
    join    account_organisation_role aor on a.account_id = aor.account_id
    join    organisation o on aor.organisation_id = o.organisation_id
    join    booking b on b.organisation_id = o.organisation_id
    join    "space" s on b.space_id = s.space_id
    join    venue v on s.venue_id = v.venue_id
    where   b.booking_id = NEW.booking_id
    and     (b.booking_meta ->> 'is_prospect_booking')::boolean is true
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create or replace function notify_task_queue_inserted()
returns trigger as $$
begin
    -- Attempt to send the notification
    begin
        perform pg_notify('task_queue_inserted', tq.task_id::text)
        from    task_queue tq
        where   tq.task_id = new.task_id;
    exception
        when others then
            -- Exception is caught but ignored.
            -- You can optionally log the error or take other actions here.
    end;

    return null;
end
$$
language PLPGSQL;

create or replace function notify_profile_details_updated()
returns trigger as $$
begin
    -- Mark `update_profile` action card as performed
    update  event_notification en
    set     event_status = 'PERFORMED'
    ,       is_deleted = true
    ,       ts_updated = now()
    from    account a
    where   en.account_id = a.account_id
    and     a.account_id = NEW.account_id
    and     en.event_name = 'update_profile'::eventnames
    and     en.event_status = 'ACTIVE'::eventstatuses;

    return NEW;
end
$$
language PLPGSQL;

create or replace function notify_venue_updated()
returns trigger as $$
begin
    -- Mark `update_location_details` action card as performed
    update  event_notification en
    set     event_status = 'PERFORMED'
    ,       is_deleted = true
    ,       ts_updated = now()
    from    venue v
    where   en.venue_id = v.venue_id
    and     v.venue_id = NEW.venue_id
    and     en.event_name = 'update_location_details'::eventnames
    and     en.event_status = 'ACTIVE'::eventstatuses;

    return NEW;
end
$$
language PLPGSQL;

create or replace function notify_space_updated()
returns trigger as $$
begin
    -- Mark `update_location_details` action card as performed
    update  event_notification en
    set     event_status = 'PERFORMED'
    ,       is_deleted = true
    ,       ts_updated = now()
    from    "space" s
    where   en.space_id = s.space_id
    and     s.space_id = NEW.space_id
    and     en.event_name = 'update_space_details'::eventnames
    and     en.event_status = 'ACTIVE'::eventstatuses;

    return NEW;
end
$$
language PLPGSQL;

create or replace function notify_organisation_updated()
returns trigger as $$
begin
    -- Mark `update_location_details` action card as performed
    update  event_notification en
    set     event_status = 'PERFORMED'
    ,       is_deleted = true
    ,       ts_updated = now()
    from    organisation o
    where   en.organisation_id = o.organisation_id
    and     o.organisation_id = NEW.organisation_id
    and     en.event_name = 'update_organisation_details'::eventnames
    and     en.event_status = 'ACTIVE'::eventstatuses;

    return NEW;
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

create or replace function notify_blacklist_updated()
    returns trigger as $$
begin
    if (TG_OP = 'DELETE') then
        perform pg_notify('blacklist_deleted'::text, row_to_json(OLD)::text);
    else
        perform pg_notify('blacklist_updated'::text, row_to_json(NEW)::text);
    end if;
    return null;
end
$$
language PLPGSQL;

-- migrate:down

drop function if exists notify_blacklist_updated;

drop function if exists send_payout_ready_analytics;

drop function if exists notify_organisation_updated;

drop function if exists notify_space_updated;

drop function if exists notify_venue_updated;

drop function if exists notify_profile_details_updated;

drop function notify_task_queue_inserted;

drop function if exists notify_booking_request_approved;

drop function if exists notify_booking_passed;

drop function if exists perform_team_member_invitation_event;

drop function if exists create_team_member_invitation_event;

drop function send_payout_notification;

drop function notify_booking_request_declined;

drop function notify_order_paid;

drop function notify_booking_request_created;

drop function notify_booking_expired;

drop function notify_direct_booking_created;

drop function notify_booking_cancelled_by_host;

drop function notify_booking_cancelled_by_customer;

drop function notify_booking_refunded;

drop function notify_booking_unpaid;

drop function notify_change_event_type_expired;
