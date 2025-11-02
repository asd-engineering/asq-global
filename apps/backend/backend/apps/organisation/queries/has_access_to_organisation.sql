-- vendor's side (vendors and team members)

select		true
from		organisation o
join		account_organisation_role aor on aor.organisation_id = o.organisation_id
where		o.organisation_id = :organisation_id
and			aor.account_id = :account_id;
