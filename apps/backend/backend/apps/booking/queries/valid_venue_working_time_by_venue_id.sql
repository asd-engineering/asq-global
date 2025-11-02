-- Retrieves `working_time` records with specified `venue_id`
-- overlapping with the provided booking time slots

select  wt.week_day
,       wt.open_time
,       wt.close_time
from    working_time wt
join    venue v on wt.venue_id = v.venue_id
where   wt.venue_id = :venue_id
and     wt.week_day = (select extract(isodow from :booking_start))
and     (extract(hour from :booking_start) * 60) + extract(minute from :booking_start) >= wt.open_time
and     (extract(hour from :booking_end) * 60) + extract(minute from :booking_end) <= wt.close_time;
