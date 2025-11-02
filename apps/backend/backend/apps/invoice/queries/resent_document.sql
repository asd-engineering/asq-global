-- fetch `task_queue` record with provided `invoice_id` and recreate the copy
-- which is pending to be sent for the user with provided email

insert into task_queue(event_name, payload)
select  tq.event_name
,       tq.payload || concat('{"email": "', :recipient_email, '", "emails": null}')::jsonb
from    task_queue tq
where   (tq.payload ->> 'invoice_id')::varchar = :invoice_id
or      (tq.payload -> 'order' -> 'booking' ->> 'payment_invoice_id')::varchar = :invoice_id
or      (tq.payload -> 'invoice' ->> 'invoice_id')::varchar = :invoice_id
order by ts_created desc
limit	1
returning *;
