with _booking_details(order_total, booking_status) as (
    select  o.order_total
    ,       b.booking_status
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    where   b.booking_id = :booking_id
),
_replacement_booking(order_total) as (
    select  o.order_total
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    where   b.booking_id = get_replacement_booking_id(:booking_id)
    limit   1
),
updated_booking as (
    update      booking b
    set         cancellation_reason = 'Replaced with another booking'
    ,           booking_status = 'CANCELLED'::bookingstatuses
    ,           is_deleted = true
    ,           is_on_change_mode = false
    ,           can_be_edited = false
    ,           ts_updated = now()
    from        _booking_details bd
    where       b.booking_id = :booking_id
    and         (
                    bd.order_total >= (select rb.order_total from _replacement_booking rb)
                    or bd.booking_status = 'PENDING'::bookingstatuses
                )
    returning   b.*
),
updated_order_item as (
    update      order_item oi
    set         order_item_status = 'CANCELLED'::orderitemstatuses
    ,           refund_id= :refund_id
    ,           ts_updated = now()
    from        _booking_details bd
    where       oi.booking_id = :booking_id
    and         (
                    bd.order_total >= (select rb.order_total from _replacement_booking rb)
                    or bd.booking_status = 'PENDING'::bookingstatuses
                )
),
updated_order as (
    update      "order" o
    set         order_status = (
                    case when :refund_id is not null
                    then 'REFUNDED'
                    else 'CANCELLED'
                    end
                )::orderstatuses
    ,           order_state = 'CLOSED_BY_HOST'::orderstates
    ,           refunded_total = :refunded_total
    ,           ts_order_dispute_dl = now()
    ,           is_on_change_mode = false
    ,           is_deleted = true
    ,           ts_updated = now()
    from        _booking_details bd
    where       o.booking_id = :booking_id
    and         (
                    bd.order_total >= (select rb.order_total from _replacement_booking rb)
                    or bd.booking_status = 'PENDING'::bookingstatuses
                )
)
select  b.*
from    updated_booking b;
