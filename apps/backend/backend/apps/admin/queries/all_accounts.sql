-- Retrieves all `account` records with specified `where` clause

select      a.*
,           r.role_type
,           aor.organisation_id
,           o.organisation_name
from        account a
left join   account_organisation_role aor on a.account_id = aor.account_id
left join   "role" r on aor.role_id = r.role_id
left join   organisation o on aor.organisation_id = o.organisation_id
where       :where
order by    a.account_id;
