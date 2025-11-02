-- insert `task_queue` record

insert into task_queue(event_name, payload)
select  :event_name
,       :payload
returning *;
