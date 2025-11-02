with _booking_details(
    minutes_before_event_start,
    order_total
) as (
    select  extract(
                epoch from (
                    b.booking_start at time zone :timezone - now() at time zone :timezone
                )
            ) / 60::int as minutes_before_event_start
    ,       o.order_total
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    join    "space" s on b.space_id = s.space_id
    where   b.booking_id = :booking_id
),
_original_booking(
    booking_id, booking_status, order_total, order_state, order_status, order_item_status, total_paid
) as (
    select  b.booking_id
    ,       b.booking_status
    ,       o.order_total
    ,       o.order_state
    ,       o.order_status
    ,       oi.order_item_status
    ,       o.total_paid
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    join    order_item oi on b.booking_id = oi.booking_id
    where   b.booking_id = get_original_booking_id(:booking_id)
    limit   1
),
updated_booking as (
    update      booking b
    set         booking_status = (
                    case when (
                        ob.booking_id is not null
                        and ob.booking_status = 'PAID'::bookingstatuses
                    )
                    then (
                        case when (bd.order_total <= ob.order_total)
                        then ob.booking_status
                        else 'PENDING'::bookingstatuses
                        end
                    )
                    else (
                        case when (:is_booking_free is true or :is_prospect is true)
                        then 'PAID'::bookingstatuses
                        else 'PENDING'::bookingstatuses
                        end
                    )
                    end
                )
                -- if there is more than 3 days before the event start, the reservation time is 3 days (4320 minutes)
    ,           reservation_time = case when bd.minutes_before_event_start - :reservation_time > 0 then :reservation_time
                -- otherwise the slot is reserved for the number of minutes left to the event start
                else bd.minutes_before_event_start end
    ,           ts_reservation_end = case when bd.minutes_before_event_start - :reservation_time > 0 then
                    (now() + interval '1 minute' * :reservation_time)
                else (now() + interval '1minute' * bd.minutes_before_event_start) end
    ,           is_on_change_mode = false
    ,           can_be_edited = (
                    case when (
                        ob.booking_id is not null
                        and ob.booking_status = 'PAID'::bookingstatuses
                    )
                    then (
                        case when (bd.order_total <= ob.order_total)
                        then false
                        else b.can_be_edited
                        end
                    )
                    else b.can_be_edited
                    end
                )
    ,           ts_updated = now()
    from        _booking_details bd
    left join   _original_booking ob on true
    where       b.booking_id = :booking_id
    and         b.booking_type = 'REQUEST'::bookingtypes
    returning   b.*
),
updated_order_items as (
    update      order_item oi
    set         order_item_status = (
                    case when (
                        ob.booking_id is not null
                        and ob.booking_status = 'PAID'::bookingstatuses
                    )
                    then (
                        case when (bd.order_total <= ob.order_total)
                        then ob.order_item_status
                        else 'PENDING'::orderitemstatuses
                        end
                    )
                    else (
                        case when (:is_booking_free is true or :is_prospect is true)
                        then 'PAID'::orderitemstatuses
                        else 'PENDING'::orderitemstatuses
                        end
                    )
                    end
                )
    ,           payment_id = case when (:is_booking_free is true) then 'total_coupon_applied' end
    ,           discount_applied = case when (:is_booking_free is true) then true else false end
    ,           ts_updated = now()
    from        _booking_details bd
    left join   _original_booking ob on true
    where       oi.booking_id = :booking_id
),
updated_order as (
    update      "order" o
    set         order_status = (
                    case when (
                        ob.booking_id is not null
                        and ob.booking_status = 'PAID'::bookingstatuses
                    )
                    then (
                        case when (bd.order_total <= ob.order_total)
                        then ob.order_status
                        else 'PENDING'::orderstatuses
                        end
                    )
                    else (
                        case when (:is_booking_free is true or :is_prospect is true)
                        then 'PAID'::orderstatuses
                        else 'PENDING'::orderstatuses
                        end
                    )
                    end
                )
    ,           order_state = (
                    case when (
                        ob.booking_id is not null
                        and ob.booking_status = 'PAID'::bookingstatuses
                    )
                    then (
                        case when (bd.order_total <= ob.order_total)
                        then ob.order_state
                        else 'PAYMENT_PENDING'::orderstates
                        end
                    )
                    else (
                        case when (:is_booking_free is true or :is_prospect is true)
                        then 'PAID'::orderstates
                        else 'PAYMENT_PENDING'::orderstates
                        end
                    )
                    end
                )
    ,           ts_host_approval_action = now()
    ,           total_paid = (
                    case when   ob.booking_id is not null and ob.booking_status = 'PAID'::bookingstatuses
                    then        case when   (o.order_total >= ob.order_total)
                                then        ob.total_paid
                                else        o.order_total
                                end
                    else        0
                    end
                )
    ,           is_on_change_mode = false
    ,           ts_updated = now()
    from        _booking_details bd
    left join   _original_booking ob on true
    where       o.booking_id = :booking_id
),
_deactivated_space as (
    update      "space" s
    set         is_active = false
    ,           ts_updated = now()
    where       s.space_id = :space_id
    and         :is_prospect is true
),
_updated_space as (
    update      "space" s
    set         space_booking_type = 'DIRECT'::spacebookingtypes
    ,           is_prospect = false
    where       s.space_id = :space_id
    and         :is_prospect is true
),
_updated_organisation as (
    update      organisation o
    set         service_fee = :service_fee
    where       o.organisation_id = (
                    select  org.organisation_id
                    from    organisation org
                    join    venue v on org.organisation_id = v.organisation_id
                    join    "space" s on v.venue_id = s.venue_id
                    where   s.space_id = :space_id
                )
    and         :is_prospect is true
)
select  b.*
from    updated_booking b;
