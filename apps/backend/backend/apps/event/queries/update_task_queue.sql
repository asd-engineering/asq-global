-- Update `task_queue` record

update      task_queue tq
set         is_delivered = coalesce(:is_delivered, tq.is_delivered)
,           is_bounced = coalesce(:is_bounced, tq.is_bounced)
,           is_opened = coalesce(:is_opened, tq.is_opened)
,           message_id = :message_id
,           ts_updated = now()
where       tq.task_id = :task_queue_id
returning   tq.is_delivered
