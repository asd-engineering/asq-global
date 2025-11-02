-- Retrieves specific `account_organisation_role` record
-- with specified `account_id`, `organisation_id`

select  aor.account_id
,       aor.organisation_id
,       aor.role_id
from    account_organisation_role aor
where   aor.account_id = :account_id
and     aor.organisation_id = coalesce(:organisation_id, aor.organisation_id)
and     aor.role_id in (select role_id from role where role_type = 'OWNER'::roletype or role_type = 'VENUE_MANAGER'::roletype);
