-- Inserts new `space_availability` records in bulk

with _inserted_values(:values__names) as (values :values)
, _deleted_space_availability as (
    delete from space_availability
    where space_availability_id in :space_availability_ids
)
insert into space_availability(space_id, slot_from, slot_to, is_opened, slot_description)
select      i.space_id
,           i.slot_from at time zone :timezone
,           i.slot_to at time zone :timezone
,           i.is_opened
,           i.reason
from        _inserted_values i
join        "space" s on s.space_id = i.space_id
on conflict (space_id, slot_from, slot_to)
do update
set         is_opened = EXCLUDED.is_opened,
            ts_updated = now()
returning   space_availability.*;
