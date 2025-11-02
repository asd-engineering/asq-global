-- Updates `account` record with specified `values`

with _fields_for_update (:values__names) as (
    values :values
),
updated_account as (
    update      account a
    set         email = coalesce(f.email, a.email)
    ,           email_verified = coalesce(f.email_verified, a.email_verified)
    ,           is_pending_update = coalesce(f.is_pending_update, a.is_pending_update)
    from        _fields_for_update f
    where       a.account_id = :account_id
    returning   a.*
)
select      ua.account_id
,           ua.email
,           ua.first_name
,           ua.last_name
,           ua.phone
,           ua.is_subscribed
,           ua.locale
,           ua.social_networks
,           ua.email_verified
,           ua.phone_verified
,           ua.is_pending_update
,           ua.account_state
,           r.role_type
,           aor.organisation_id
,           ua.chat_token
,           ua.chat_user_id::text
,           i.image_url as avatar_image
from        updated_account ua
left join   account_organisation_role aor on ua.account_id = aor.account_id
left join   "role" r on r.role_id = aor.role_id
left join 	image i on i.entity_type = 'ACCOUNT' and i.entity_id = ua.account_id;
