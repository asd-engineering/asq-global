-- Insert or get `chat` record

with _inserted_chat as (
    insert into chat(chat_type, organisation_id, account_id, entity_id, chat_user_id)
    values(
                :chat_type
    ,           case when :chat_type = 'BOOKING'::chattypes then get_booking_organisation_id(:entity_id)
                when :chat_type = 'SPACE'::chattypes then get_space_organisation_id(:entity_id)
                when :chat_type = 'VENUE'::chattypes then (select organisation_id from venue where venue_id = :entity_id)
                when :chat_type = 'SUPPORT'::chattypes then 0
                end
    ,           (:account_id) -- brackets need because account_id can be a sub-query
    ,           case when :chat_type = 'SUPPORT'::chattypes then 0
                else :entity_id
                end
    ,           :chat_user_id
    )
    on conflict (organisation_id, account_id, entity_id, chat_type)
    do update   set ts_updated = now()
    returning   chat.*
)
select      c.chat_id
,           c.chat_type
,           c.channel_id
,           c.organisation_id
,           c.account_id as customer_id
,           c.entity_id
,           c.is_deleted
,           c.chat_user_id
,           c.ts_updated
,           s1.space_name
,           coalesce(v1.venue_name, v2.venue_name, v3.venue_name) as venue_name
,           b.booking_start at time zone :timezone as booking_date
from        _inserted_chat c
left join   "space" s1 on s1.space_id = c.entity_id and c.chat_type = 'SPACE'::chattypes
left join	venue v1 on v1.venue_id = s1.venue_id
left join   venue v2 on v2.venue_id = c.entity_id and c.chat_type = 'VENUE'::chattypes
left join   booking b on b.booking_id = c.entity_id and c.chat_type = 'BOOKING'::chattypes
left join   "space" s2 on s2.space_id = b.space_id
left join   venue v3 on v3.venue_id = s2.venue_id;
