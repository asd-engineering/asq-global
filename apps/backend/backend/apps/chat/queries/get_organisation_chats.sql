-- Retrieve all the chats related to the organisation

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
join   		organisation o on c.organisation_id = o.organisation_id
join   		account_organisation_role aor on o.organisation_id = aor.organisation_id
join        account a on aor.account_id = a.account_id
where       a.account_id = :account_id;
