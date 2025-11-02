-- Retrieve all `booking` records for venue

select	b.*
from    booking b
join    space s on b.space_id = s.space_id
join    venue v on v.venue_id = s.venue_id
join    event_notification en on v.venue_id = en.venue_id
where   en.venue_id = :venue_id
and     b.booking_start::date = now()::date
and     b.booking_status in ('PAID', 'PENDING')
and     en.event_name = 'day_overview'
and     en.ts_created::date = now()::date
union all
select	b.*
from    booking b
join    venue v on v.venue_id = b.venue_id
join    event_notification en on v.venue_id = en.venue_id
where   en.venue_id = :venue_id
and     b.booking_start::date = now()::date
and     b.booking_status in ('PAID', 'PENDING')
and     en.event_name = 'day_overview'
and     en.ts_created::date = now()::date;
