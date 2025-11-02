-- Set `event_notification` record read status

update  event_notification en
set     is_read = true
,       ts_updated = now()
where   :where
returning en.*
