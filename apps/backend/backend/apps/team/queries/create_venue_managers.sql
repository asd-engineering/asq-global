-- Retrieve all `account` team member records for particular vendor

with _inserted_account_organisation_role as (
    insert into account_organisation_role (:values__names)
    values      :values
    returning *
)
select  a.*
,       r.role_type
,       aor.organisation_id
from    account a
left join    _inserted_account_organisation_role aor on aor.account_id = a.account_id
left join    organisation o on aor.organisation_id = o.organisation_id
left join    "role" r on r.role_id = aor.role_id
where   o.organisation_id = (:organisation_id)
and     :where;
