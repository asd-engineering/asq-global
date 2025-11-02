-- Cancel specific booking

with cancelled_booking as (
    update      booking b
    set         booking_status = 'CANCELLED'::bookingstatuses
    ,           cancellation_reason = 'Unpaid booking is force cancelled by another booking (5 unpaid bookings rule)'
    ,           ts_updated = now()
    where       b.booking_id = :booking_id
    returning   b.*
),
updated_order_items as (
    update      order_item oi
    set         order_item_status = 'CANCELLED'
    ,           ts_updated = now()
    where       oi.booking_id = :booking_id
    and         oi.order_item_status = 'PENDING'
),
updated_orders as (
    update      "order"o
    set         order_status = 'CANCELLED'
    ,           order_state = 'CLOSED_BY_CUSTOMER'
    ,           ts_updated = now()
    where       o.booking_id = :booking_id
    and         o.order_status = 'PENDING'
)
select  *
from    cancelled_booking
limit   1;
