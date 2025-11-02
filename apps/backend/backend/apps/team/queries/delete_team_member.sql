-- Delete team member from the account_organisation_role

with _deleted_team_member as (
    delete from account_organisation_role aor
    where aor.organisation_id = :organisation_id
    and aor.account_id = (select account_id from account where email = :email)
    returning   aor.*
)
select  a.account_id
,       a.email
,       a.first_name
,       a.last_name
,       a.phone
,       a.is_subscribed
,       a.locale
,       a.social_networks
,       a.email_verified
,       a.phone_verified
,       a.is_pending_update
,       a.account_state
,       r.role_type
,       aor.organisation_id
from    account a
left join    account_organisation_role aor on aor.account_id = a.account_id
left join    organisation o on aor.organisation_id = o.organisation_id
left join    "role" r on r.role_id = aor.role_id
where        aor.organisation_id = :organisation_id
and          a.email != :email;
