-- Retrieves `account` record by account_id

select  a.account_id
,       a.email
,       a.email_verified
,       a.first_name
,       a.last_name
,       a.phone
,       a.phone_verified
,       a.is_pending_update
,       a.social_networks
,       a.locale
,       a.is_subscribed
,       r.role_type
,       aor.organisation_id
,       a.chat_token
from    account a
left join account_organisation_role aor on a.account_id = aor.account_id
left join "role" r on aor.role_id = r.role_id
where   a.account_id = :account_id::int;
