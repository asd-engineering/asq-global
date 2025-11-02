-- Updates specific `account` restoring the initial user role
--- If the user is a member of the organisation (vendor or team member),
--- the `account_state` `VENDOR` is assigned on logout so next time the user logs in, they will be in the vendor mode.
--- If the user is a booker without any organisation relation, the `account_state` `BOOKER` is preserved.

with _updated_account as (
    update      account a
    set         account_state = (
                    case when aor.account_id is not null then 'VENDOR'::accountstates
                    else 'BOOKER'::accountstates end
                )
    from        account ia
    left join   account_organisation_role aor on ia.account_id = aor.account_id
    where       a.account_id = :account_id
    and         ia.account_id = :account_id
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
