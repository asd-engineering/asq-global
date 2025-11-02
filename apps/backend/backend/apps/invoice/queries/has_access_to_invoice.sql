-- return `true` if the account_id relates to the invoice_id

-- the payer or booker has access to the order invoice/refund
select		true
from		invoice i
join		"order" o on i.order_id = o.order_id
join        booking b on o.booking_id = b.booking_id
join    	rel_booking_account rba on rba.booking_id = b.booking_id and rba.account_id = :account_id
where		i.invoice_id = :invoice_id
union
-- the organisation members have access to the order payouts
select		true
from		invoice i
join		"order" o on i.order_id = o.order_id
join		booking b on o.booking_id = b.booking_id
join		organisation org on b.organisation_id = org.organisation_id
join		account_organisation_role aor on aor.organisation_id = org.organisation_id
and			aor.account_id = :account_id
join		account a on a.account_id = aor.account_id
where		i.invoice_id = :invoice_id;
