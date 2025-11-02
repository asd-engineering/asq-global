-- Retrieve all `vendor_payout` records for a host user with specified `account_id`

select  distinct vp.payout_id
,       vp.total_payout as payout_amount
,       vp.invoice_id
,       vp.ts_created
,       vp.payout_status
,       b.booking_id
,       b.booking_start
,       b.booking_end
,       a.first_name  -- booker name
,       a.last_name  -- booker name
,       i.invoice_type
from    vendor_payout vp
join    "order" o on vp.order_id = o.order_id
join    invoice i on o.order_id = i.order_id and i.invoice_type = 'PAYOUT'::invoicetypes
join    booking b on b.booking_id = o.booking_id
join    rel_booking_account rba on b.booking_id = rba.booking_id
        and rba.relation_type = 'booker'::bookingaccountrelationtypes
join    account a on rba.account_id = a.account_id
where   b.organisation_id = :organisation_id
union
select  null as payout_id
,       case when (i.invoice_type = 'REFUND'::invoicetypes) then
            o.refunded_total
        else o.total_paid end payout_amount
,       i.invoice_id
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
join    organisation org on b.organisation_id = org.organisation_id
join    account_organisation_role aor on org.organisation_id = aor.organisation_id
join    account a on aor.account_id = a.account_id
where   a.account_id = :account_id
and     o.order_status in ('PAID', 'CANCELLED', 'PASSED', 'REFUNDED')
and     i.invoice_type <> 'PAYOUT'::invoicetypes
and     b.is_afterpay_requested
order by ts_created;
