-- vendor's side (vendors and team members)

select		true
from		organisation o
join		account_organisation_role aor on aor.organisation_id = o.organisation_id
join        venue v on o.organisation_id = v.organisation_id
join        "space" s on v.venue_id = s.venue_id
:where
and			aor.account_id = :account_id;
