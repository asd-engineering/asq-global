with _replacement_booking as (
    select  o.order_total
    ,       b.booking_id
    from    booking b
    join    "order" o on b.booking_id = o.booking_id
    where   b.booking_id = get_replacement_booking_id(:booking_id)
)
select  b.booking_status
,       now() > o.ts_order_cancellation_dl as has_cancellation_dl_passed
,       now() > b.slot_start as has_event_started
,       (
            b.booking_meta is not null
            and b.booking_meta -> 'coupon' is not null
            and (b.booking_meta -> 'coupon' ->> 'discount_percentage')::int = 100
            and o.order_total = 0
        ) as is_booking_free
,       o.order_total > rb.order_total as is_new_booking_cheaper
,       o.order_total - rb.order_total as price_difference
,       o.order_id
,       oi.payment_id
from    booking b
join    "order" o on b.booking_id = o.booking_id
join    order_item oi on b.booking_id = oi.booking_id
join    _replacement_booking rb on true
where   b.booking_id = :booking_id
limit   1;
