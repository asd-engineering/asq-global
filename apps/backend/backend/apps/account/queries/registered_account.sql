-- Creates new `account` record

with _get_old_email as (
    select email
    from   account a
    where  a.phone = :phone
),
_inserted_account as (
    insert into account(
        email
    ,   first_name
    ,   last_name
    ,   phone
    ,   is_subscribed
    ,   locale
    ,   email_verified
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
    ,   :phone
    ,   :is_subscribed
    ,   :locale
    ,   false
    ,   false
    ,   false
    ,   :account_state
    ,   'email'
    ,   jsonb_build_object(
            'ALLOWED_TO_ACTIVATE_SPACES_WITHOUT_SYNC', :allowed_to_activate_spaces_without_sync,
            'ALLOWED_TO_SET_SPACE_BOOKING_TYPES', :allowed_to_set_space_booking_types,
            'ALLOWED_TO_CANCEL_PAID_BOOKINGS_AS_VENDOR', :allowed_to_cancel_paid_bookings_as_vendor
        )
    )
    --The ON CONFLICT code solves the problem where a user used a wrong e-mail address during signup
    --	This way the frontend team can use the registration api endpoint with the need for patching the original
    on conflict (phone)
    do update
    set     email = lower(excluded.email)
    where   account.phone = excluded.phone
    and     account.email != excluded.email
    and     account.first_name = excluded.first_name
    and     account.last_name = excluded.last_name
    and     account.account_state = excluded.account_state
    and     account.email_verified = false
    returning   *
)
select          account_id
    ,           email
    ,           (select email from _get_old_email) as old_email
    ,           email_verified
    ,           first_name
    ,           last_name
    ,           phone
    ,           phone_verified
    ,           is_pending_update
    ,           social_networks
    ,           locale
    ,           is_subscribed
    ,           is_pending_update
    ,           account_state
    ,           chat_token
    ,           chat_user_id::text
    ,           case when ia.ts_updated is null then true
                else false end is_created
from        _inserted_account ia;
