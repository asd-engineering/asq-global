select      v.contact_name
,           s.space_id
from        "space" s
join   		venue v on s.venue_id = v.venue_id
where       :where;
