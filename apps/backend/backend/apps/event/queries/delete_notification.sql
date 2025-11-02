-- Soft delete of the `event_notification` record

update      event_notification en
set         is_deleted = true
,           event_status = 'EXPIRED'::eventstatuses
,           ts_updated = now()
where       :where
returning   en.*
