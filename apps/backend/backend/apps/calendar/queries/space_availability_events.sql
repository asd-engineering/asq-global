-- Retrieve all `space_availability` records by specified `space_id`
-- Get only closed slots for the calendar excluding past dates

select  sa.*
from    space_availability sa
where   sa.space_id = :space_id
and     sa.is_opened is false
and     sa.slot_from > now() - interval '1 day';
