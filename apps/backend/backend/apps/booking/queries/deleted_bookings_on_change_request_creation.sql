with _cancelled_bookings as (
    update  booking b
    set     booking_status = 'CANCELLED'::bookingstatuses
    ,       origin_id = null
    ,       is_on_change_mode = false
    ,       is_deleted = true
    ,       can_be_edited = false
    ,       is_visible = false
    ,       ts_updated = now()
    where   :where
    returning b.*
),
cancelled_order_items as (
    update  order_item oi
    set     order_item_status = 'CANCELLED'::orderitemstatuses
    ,       ts_updated = now()
    from    _cancelled_bookings b
    where   oi.booking_id = b.booking_id
),
_cancelled_orders as (
    update  "order" o
    set     order_status = 'CANCELLED'::orderstatuses
    ,       order_state = 'CLOSED_BY_CUSTOMER'::orderstates
    ,       is_on_change_mode = false
    ,       is_deleted = true
    ,       ts_updated = now()
    from    _cancelled_bookings b
    where   o.booking_id = b.booking_id
)
select  b.*
from    _cancelled_bookings b;
