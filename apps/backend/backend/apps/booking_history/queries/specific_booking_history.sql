select  bh.booking_status
,       bh.order_status
,       bh.order_state
,       bh.ts_created
from    booking_history as bh
where   bh.booking_id = :booking_id
order   by bh.ts_created desc;
