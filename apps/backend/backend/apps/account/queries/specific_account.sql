-- Retrieves specific `account` record with specified `where` clause

select      a.account_id
,           a.email
,           a.first_name
,           a.last_name
,           a.phone
,           a.is_subscribed
,           a.locale
,           a.social_networks
,           a.email_verified
,           a.phone_verified
,           a.is_pending_update
,           a.account_state
,           r.role_type
,           o.organisation_id
,           o.organisation_name
,           i.image_url as avatar_image
,           a.chat_token
,           a.chat_user_id::text
,           a.is_admin
,           a.event_permissions
from        account a
left join   account_organisation_role aor on aor.account_id = a.account_id
left join   organisation o on aor.organisation_id = o.organisation_id
left join   booking b on o.organisation_id = b.organisation_id
left join   rel_booking_account rba on rba.account_id = a.account_id
left join   booking b2 on rba.booking_id = b2.booking_id
left join   "role" r on r.role_id = aor.role_id
left join   "image" i on a.account_id = i.entity_id and i.entity_type = 'ACCOUNT'::imageentitytypes
where       :where
and         a.is_deleted is false
limit       1;
