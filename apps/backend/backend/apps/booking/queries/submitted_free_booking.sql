-- Submit free booking. Update booking, order and order item status to 'PAID'

with updated_order as (
    update      "order" o
    set         order_status = 'PAID'::orderstatuses
    ,           order_state = 'PAID'::orderstates
    ,           total_paid = 0
    ,           ts_updated = now()
    from        booking b
    where       o.booking_id = b.booking_id
    and         b.booking_id = :booking_id
)
, updated_order_items as (
    update      order_item as oi
    set         order_item_status = 'PAID'::orderitemstatuses
    ,           payment_id = 'total_coupon_applied'
    ,           discount_applied = true
    ,           ts_updated = now()
    from        booking b
    join        "order" o on o.booking_id = b.booking_id
    where       b.booking_id = o.booking_id
    and         oi.order_id = o.order_id
    and         b.booking_id = :booking_id
)
update      booking b
set         booking_status = 'PAID'::bookingstatuses
,           ts_updated = now()
where       b.booking_id = :booking_id
returning   b.*;
