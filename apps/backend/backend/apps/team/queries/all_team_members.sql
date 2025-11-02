-- Retrieve all `account` team member records for particular vendor

select  a.*
,       r.role_type
,       aor.organisation_id
,       i.image_url as avatar_image
from    account a
left join    account_organisation_role aor on aor.account_id = a.account_id
left join    organisation o on aor.organisation_id = o.organisation_id
left join    "role" r on r.role_id = aor.role_id
left join    "image" i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
where   o.organisation_id = (:organisation_id)
and     :where;
