-- space availability updates from the external calendar
--- resolution order:
--- 1. Get all existing space availability records which overlap with the pending for update calendar events
--- 2. Get all existing space booking records which overlap with the pending for update calendar events
--- 3. Merge conflicting records into one subquery
--- 4. Return conflicting records to the flow

with    _availability_to_update(:values__names) as (values :values),
-- get space availability intersections
space_availability_intersections as (
	select	sa.space_availability_id, au.calendar_event_uid
	from	_availability_to_update au
	join	space_calendar sc on sc.calendar_id = au.calendar_id
	join	"space" s on s.space_id = sc.space_id
	join	space_availability sa on sa.space_id = s.space_id
	-- must overlap with the pending for update event
	where	tstzrange(
	            au.slot_from  -- this is in UTC
	        ,   au.slot_to  -- this is in UTC
	        ,   '()'
	        )
	        &&
	        tstzrange(
	            sa.slot_from at time zone 'utc'
	        ,   sa.slot_to at time zone 'utc'
	        ,   '()'
	        )
	-- slot must be closed
	and		sa.is_opened is false
	-- excluding self record
    and     sa.calendar_event_uid != au.calendar_event_uid
),
-- get current space booking intersections
space_booking_intersections as (
	select	b.booking_id, au.calendar_event_uid
	from	_availability_to_update au
	join	space_calendar sc on sc.calendar_id = au.calendar_id
	join	"space" s on s.space_id = sc.space_id
	join	booking b on b.space_id = s.space_id
	where	tstzrange(
	            au.slot_from  -- this is in UTC
	        ,   au.slot_to  -- this is in UTC
	        ,   '()'
	        )
	        &&
	        tstzrange(
	            b.slot_start at time zone 'utc'
	        ,   b.slot_end at time zone 'utc'
	        ,   '()'
	        )
	and		b.booking_status in ('PENDING', 'PAYMENT_PROCESSING', 'PAID')
)
-- select conflicting availability records
select	sa2.*
from	space_availability sa2
where	sa2.calendar_event_uid in (
            select	sai.calendar_event_uid
            from	space_availability_intersections sai
            union all
            select	sbi.calendar_event_uid
            from	space_booking_intersections sbi
        );
