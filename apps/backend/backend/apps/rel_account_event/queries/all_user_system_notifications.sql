select  rae.account_id
,       rae.event_id
,       e.event_name
,       e.email
,       e.sms
,       rae.is_enabled
from    rel_account_event rae
join    account a on a.account_id = rae.account_id
join    "event" e on e.event_id = rae.event_id
where   a.account_id = :account_id;
