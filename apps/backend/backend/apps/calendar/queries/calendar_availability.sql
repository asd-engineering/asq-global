-- Inserts new `space_availability` records in bulk

with _availability_to_insert(:values__names) as (values :values)
insert into space_availability(
    space_id, slot_from, slot_to, is_opened, calendar_event_uid, calendar_id, slot_name, slot_description
)
select      distinct on (i.slot_from, i.slot_to)
            sc.space_id
,           i.slot_from
,           i.slot_to
,           i.is_opened
,           i.calendar_event_uid
,           i.calendar_id
,           i.slot_name
,           i.slot_description
from        _availability_to_insert i
join        space_calendar sc on sc.calendar_id = i.calendar_id
join        "space" s on sc.space_id = s.space_id
join        venue v on s.venue_id = v.venue_id
on conflict (space_id, slot_from, slot_to)
do update
set         is_opened = excluded.is_opened
,           ts_updated = now()
returning   space_availability.*;
