-- Fetch all bookings with payouts

select      b.booking_id
,           v.venue_name
,           s.space_name
,           vp.iban_name
,           vp.total_paid as amount_paid
,           vp.total_payout as payout_amount
,           vp.iban_number
,           i.invoice_id as invoice_number
,           to_char(i.ts_created at time zone :timezone, 'DD-MM-YYYY') as invoice_date
,           vp.payout_status
,           vp.payout_id
,           to_char(vp.ts_created at time zone :timezone, 'DD-MM-YYYY HH24:MI') as payout_date
from        booking b
join        "order" o on b.booking_id = o.booking_id
join        invoice i on o.order_id = i.order_id
join        "space" s on b.space_id = s.space_id
join        venue v on s.venue_id = v.venue_id
join        vendor_payout vp on o.order_id = vp.order_id
where       i.invoice_type = 'PAYOUT'::invoicetypes
and         b.booking_status = 'PASSED'::bookingstatuses
order by    i.ts_created desc;
