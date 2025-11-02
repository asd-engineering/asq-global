-- Check `organisation` that organisation_name == company_name

select true
from   organisation o
join   account_organisation_role aor on o.organisation_id = aor.organisation_id
where  aor.account_id = :account_id
and    o.organisation_name = :bank_ascription;
