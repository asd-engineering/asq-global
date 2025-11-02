-- vendor's side (vendors and team members)
select		true
from		booking b
join		account_organisation_role aor on aor.organisation_id = b.organisation_id
where		b.booking_id = :booking_id
and			aor.account_id = :account_id
and         :account_state = 'VENDOR'::accountstates
union
-- booker's side (booker or payer)
select		true
from		booking b
join        rel_booking_account rba on b.booking_id = rba.booking_id
join		account a on rba.account_id = a.account_id
where		b.booking_id = :booking_id
and			a.account_id = :account_id
and         :account_state = 'BOOKER'::accountstates;
