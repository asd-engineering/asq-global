-- Retrieve all `account` records with admin privileges

select      a.*
,           r.role_type
,           aor.organisation_id
,           i.image_url as avatar_image
from        account a
left join   account_organisation_role aor on a.account_id = aor.account_id
left join   "role" r on aor.role_id = r.role_id
left join   "image" i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
where       a.is_admin is true
order by    a.account_id;
