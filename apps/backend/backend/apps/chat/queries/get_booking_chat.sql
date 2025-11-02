-- Get specific booking chat related to the account with provided ID.
-- Account must be a valid booking creator or payer.

select      c.chat_id
,           c.chat_type
,           c.channel_id
,           c.organisation_id
,           c.account_id as customer_id
,           c.entity_id
,           c.is_deleted
,           c.chat_user_id
,           c.ts_updated
from        chat c
join   		booking b on b.booking_id = c.entity_id and c.chat_type = 'BOOKING'::chattypes
join   		rel_booking_account rba on b.booking_id = rba.booking_id
join        account a on rba.account_id = a.account_id
where       a.account_id = :account_id
and         c.entity_id = :booking_id;
