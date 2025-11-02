-- Retrieves `working_time` records with specified `space_id`

select  wt.week_day
,       wt.open_time
,       wt.close_time
from    working_time wt
join    venue v on wt.venue_id = v.venue_id
join    "space" s on wt.venue_id = s.venue_id
where   wt.venue_id = v.venue_id
and     s.space_id = :space_id;
