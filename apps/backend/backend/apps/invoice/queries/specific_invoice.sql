-- Fetch specific `invoice` record

select  i.invoice_year
,       i.invoice_month
,       i.invoice_number
,       i.invoice_id
,       i.invoice_type
,       i.order_id
,       i.ts_created at time zone :timezone as ts_created
from    invoice i
join    "order" o on i.order_id = o.order_id
join    booking b on o.booking_id = b.booking_id
where   :where;
