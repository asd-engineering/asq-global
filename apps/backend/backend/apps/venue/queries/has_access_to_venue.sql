-- vendor's side (vendors and team members)

select		true
from		organisation o
join		account_organisation_role aor on aor.organisation_id = o.organisation_id
join        venue v on o.organisation_id = v.organisation_id
where		v.venue_id = :venue_id
and			aor.account_id = :account_id;
