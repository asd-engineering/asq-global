-- Retrieve all `event_notification` records for a user with specified `account_id`

select  en.*
,       e.internal as is_global
from    event_notification en
join    "event" e on e.event_name = en.event_name
where   :where
order by en.event_notification_id desc;
