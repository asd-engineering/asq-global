-- update availability records with no conflicts

with    _availability_to_update(:values__names) as (values :values)
update	space_availability sa
set		slot_from = au.slot_from
,		slot_to = au.slot_to
,       slot_name = au.slot_name
,       slot_description = au.slot_description
,		ts_updated = now()
from	_availability_to_update au
where	sa.space_availability_id not in :conflicting_ids_values
and		sa.calendar_event_uid = au.calendar_event_uid
or      sa.space_availability_id::varchar = au.calendar_event_uid::varchar
returning sa.*;
