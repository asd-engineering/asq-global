select  case when similarity(lower(s.internal_name), :search_query) > 0.15 then s.internal_name end as space
,       case when similarity(lower(s.venue_name), :search_query) > 0.15 then s.venue_name end as venue
,       case when similarity(lower(s.city_name), :search_query) > 0.15 then s.city_name end as city
,       case when similarity(lower(s.region_name), :search_query) > 0.15 then s.region_name end as region
from    search_data s;
