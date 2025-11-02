-- Fetch specific `account` record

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
,       a.chat_token
,       r.role_type
,       org.organisation_id
from    "order" o
join    booking b on o.booking_id = b.booking_id
join    rel_booking_account rba on b.booking_id = rba.booking_id
join    account a on a.account_id = rba.account_id
left join    account_organisation_role aor on aor.account_id = a.account_id
left join    organisation org on org.organisation_id = aor.organisation_id
left join    "role" r on aor.role_id = r.role_id
where :where;
