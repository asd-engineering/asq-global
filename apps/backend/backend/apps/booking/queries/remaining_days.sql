-- Get the number of minutes to the event start and whether the reservation can be extended

with _remaining_minutes_before_the_event_start as (
	select  extract(
	            epoch from (b.booking_start - now())
	        ) / 60::int as minutes_before_event_start
	,       b.is_reservation_extended
	,		extract(
	            epoch from (b.booking_start - b.ts_reservation_end)
	        ) / 60::int as extension_time
	from 	booking b
	join    "space" s on b.space_id = s.space_id
	join    venue v on s.venue_id = v.venue_id
	where   b.booking_id = :booking_id::int
)
select  b.minutes_before_event_start
,		case when (b.minutes_before_event_start < 4320)
        then false else not b.is_reservation_extended end can_reservation_be_extended
,		b.extension_time
from 	_remaining_minutes_before_the_event_start b;
