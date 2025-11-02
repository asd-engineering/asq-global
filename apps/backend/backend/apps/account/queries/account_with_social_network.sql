-- Inserts or update if exists `account` record

with _inserted_account as (
    insert into account (
        email
    ,   first_name
    ,   last_name
    ,   social_networks
    ,   email_verified
    ,   is_subscribed
    ,   locale
    ,   phone_verified
    ,   is_pending_update
    ,   account_state
    ,   signup_source
    ,   event_permissions
    )
    values (
        lower(:email)  -- account emails are always in lowercase
    ,   :first_name
    ,   :last_name
    ,   :social_networks
    ,   :email_verified
    ,   false
    ,   :locale
    ,   false
    ,   false
    -- default account state is booker
    ,   coalesce(:account_state, 'BOOKER')::accountstates
    ,   :social_network_name
    ,   jsonb_build_object(
            'ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC', :allowed_to_activate_spaces_without_sync,
            'ALLOWED_TO_SET_SPACE_BOOKING_TYPES', :allowed_to_set_space_booking_types,
            'ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR', :allowed_to_cancel_paid_bookings_as_vendor
        )
    ) on conflict (email)
    do update
    set     first_name = coalesce(account.first_name, :first_name)
    ,       last_name = coalesce(account.last_name, :last_name)
    ,       social_networks = :social_networks
    ,       email_verified = coalesce(account.email_verified, :email_verified)
    ,       account_state = coalesce(:account_state, account.account_state)
    ,       ts_updated = now()
    returning *
),
-- insert avatar image from the social network is not exists
_inserted_account_avatar as (
    insert into "image" (entity_id, entity_type, image_url)
    select  a.account_id
    ,       'ACCOUNT'::imageentitytypes
    ,       :avatar_image_url
    from    _inserted_account a
    where   not exists (
                select  i.image_url
                from    "image" i
                where   i.entity_type = 'ACCOUNT'::imageentitytypes
                and     i.entity_id = a.account_id
            )
    and     :avatar_image_url is not null
)
select  ia.account_id
,       ia.email
,       ia.first_name
,       ia.last_name
,       ia.phone
,       ia.is_subscribed
,       ia.locale
,       ia.social_networks
,       ia.email_verified
,       ia.phone_verified
,       ia.is_pending_update
,       ia.account_state
,       ia.chat_token
,       ia.chat_user_id::text
,       r.role_type
,       o.organisation_id
,       :avatar_image_url as avatar_image
,       case when ia.ts_updated is null then true
        else false end is_created
,       ia.event_permissions
,       ia.ts_updated
from    _inserted_account ia
left join    account_organisation_role aor on aor.account_id = ia.account_id
left join    organisation o on o.organisation_id = aor.organisation_id
left join    "role" r on aor.role_id = r.role_id;
