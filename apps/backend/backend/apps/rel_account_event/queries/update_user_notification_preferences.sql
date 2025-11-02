with inserted_user_notification_preferences as (
    insert into rel_account_event(:values__names)
    values      :values
    on conflict (account_id, event_id)
    do  update
    set is_enabled = excluded.is_enabled
    ,   ts_updated = now()
    returning *
)
select  rae.account_id
,       rae.event_id
,       e.event_name
,       e.email
,       e.sms
,       rae.is_enabled
from    inserted_user_notification_preferences rae
join    "event" e on e.event_id = rae.event_id;
