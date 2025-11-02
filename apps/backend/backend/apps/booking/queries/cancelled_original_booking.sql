with original_booking(booking_id) as (
    select  b.booking_id
    from    booking b
    where   b.booking_id = get_original_booking_id(:booking_id)
),
updated_original_booking as (
    update      booking b
    set         cancellation_reason = 'Replaced with another booking'
    ,           booking_status = 'CANCELLED'::bookingstatuses
    ,           is_deleted = true
    ,           is_on_change_mode = false
    ,           can_be_edited = false
    ,           ts_updated = now()
    from        original_booking ob
    where       ob.booking_id is not null and b.booking_id = ob.booking_id
    returning   b.*
),
updated_replacement_booking as (
    update      booking b
    set         can_be_edited = false
    ,           ts_updated = now()
    from        original_booking ob
    where       ob.booking_id is not null and b.booking_id = :booking_id
),
updated_original_order_item as (
    update      order_item oi
    set         order_item_status = 'CANCELLED'::orderitemstatuses
    ,           ts_updated = now()
    from        original_booking ob
    where       ob.booking_id is not null and oi.booking_id = ob.booking_id
),
updated_original_order as (
    update      "order" o
    set         order_status = 'CANCELLED'::orderstatuses
    ,           order_state = 'CLOSED_BY_CUSTOMER'::orderstates
    ,           is_on_change_mode = false
    ,           is_deleted = true
    ,           ts_updated = now()
    from        original_booking ob
    where       ob.booking_id is not null and o.booking_id = ob.booking_id
)
select  b.*
from    updated_original_booking b;
