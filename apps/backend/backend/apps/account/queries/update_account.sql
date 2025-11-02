-- Updates specific `account` record with specified `account_id`

with _prepared_fields (:values__names) as (values :values),
updated_account as (
    update      account a
    set         first_name = coalesce(p.first_name::varchar, a.first_name)
    ,           last_name = coalesce(p.last_name::varchar, a.last_name)
    ,           locale = coalesce(p.locale::varchar, a.locale)
    ,           email_verified = coalesce(p.email_verified::boolean, a.email_verified)
    ,           is_pending_update = coalesce(p.is_pending_update::boolean, a.is_pending_update)
    ,           phone_verified = coalesce(p.phone_verified::boolean, a.phone_verified)
    ,           account_state = coalesce(p.account_state, a.account_state)
    ,           is_subscribed = coalesce(p.is_subscribed::boolean, a.is_subscribed)
    ,           ts_last_seen = case when p.last_seen is true then now() else a.ts_last_seen end
    ,           ts_updated = case when p.trigger_updated_at is true then now() else a.ts_updated end
    from        _prepared_fields p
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
,       i.image_url as avatar_image
,       ua.chat_token
,       ua.chat_user_id::text
,       ua.is_admin
from    updated_account ua
left join   account_organisation_role aor on aor.account_id = ua.account_id
left join   "role" r on aor.role_id = r.role_id
left join   "image" i on ua.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes;
