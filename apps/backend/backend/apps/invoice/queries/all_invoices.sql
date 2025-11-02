-- Fetch `invoice` records with the specified `where` clause

select      distinct i.invoice_year
,           i.invoice_month
,           i.invoice_number
,           i.invoice_id
,           i.invoice_type
,           i.order_id
,           i.ts_created at time zone :timezone as ts_created
,           case when i.invoice_type = 'PAYOUT' then vp.payout_status end payout_status
from        invoice i
join        "order" o on i.order_id = o.order_id
join        booking b on o.booking_id = b.booking_id
left join   rel_booking_account rba on b.booking_id = rba.booking_id
join        organisation o2 on b.organisation_id = o2.organisation_id
join        account_organisation_role aor on o2.organisation_id = aor.organisation_id
join        account a on aor.account_id = a.account_id
join        "role" r on aor.role_id = r.role_id
left join   vendor_payout vp on o.order_id = vp.order_id
where       :where;
