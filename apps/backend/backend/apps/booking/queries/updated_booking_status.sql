-- Update status of the specific `booking` record

update      booking b
set         booking_status = case when (b.is_afterpay_requested and b.booking_status = 'PASSED') then
                b.booking_status
            else coalesce(:booking_status, b.booking_status) end
,           ts_updated = now()
from        "order" o
where       o.order_id = :order_id
and         o.booking_id = b.booking_id
returning   b.booking_id;
