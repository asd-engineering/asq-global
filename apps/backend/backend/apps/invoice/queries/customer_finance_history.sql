-- Retrieve all `invoice` records for a guest user with specified `account_id`

select  case when (i.invoice_type = 'REFUND'::invoicetypes) then
            o.refunded_total
        else o.total_paid end payout_amount
,       i.invoice_id as invoice_id
,       i.ts_created
,       'COMPLETED' as payout_status
,       b.booking_id
,       b.booking_start
,       b.booking_end
,       a.first_name
,       a.last_name
,       i.invoice_type
from    invoice i
join    "order" o on i.order_id = o.order_id
join    booking b on b.booking_id = o.booking_id
join    rel_booking_account rba on b.booking_id = rba.booking_id
join    account a on rba.account_id = a.account_id
where   a.account_id = :account_id
and     o.order_status in ('PAID', 'CANCELLED', 'PASSED', 'REFUNDED')
and     i.invoice_type <> 'PAYOUT'::invoicetypes
and     not b.is_afterpay_requested
order by ts_created;
