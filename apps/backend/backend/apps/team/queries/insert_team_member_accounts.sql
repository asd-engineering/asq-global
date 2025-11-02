-- Insert new anonymous team member accounts

with _inserted_account as (
    insert into account (:values__names)
    values      :values
    returning *
)
select  ia.*
,       r.role_type
,       o.organisation_id
from    _inserted_account ia
left join    account_organisation_role aor on aor.account_id = ia.account_id
left join    organisation o on o.organisation_id = aor.organisation_id
left join    "role" r on aor.role_id = r.role_id;
