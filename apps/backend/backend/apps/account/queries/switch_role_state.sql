-- Updates specific `account` record with specified `role_state`

with _updated_account as (
    update      account a
    set         account_state = coalesce(:role_state, a.account_state)
    where       a.account_id = :account_id
    returning   a.*
)
select  ua.account_id
,       ua.email
,       ua.first_name
,       ua.last_name
,       ua.phone
,       ua.is_subscribed
,       ua.locale
,       ua.social_networks
,       ua.email_verified
,       ua.phone_verified
,       ua.is_pending_update
,       ua.account_state
,       r.role_type
,       aor.organisation_id
,       ua.chat_token
,       ua.chat_user_id::text
from    _updated_account ua
left join    account_organisation_role aor on aor.account_id = ua.account_id
left join    "role" r on aor.role_id = r.role_id;
