-- fetch the venue working time records by the provided space ID

select  wt.*
from    working_time wt
join    venue v on wt.venue_id = v.venue_id
join    "space" s on v.venue_id = s.venue_id
where   s.space_id = :space_id;
