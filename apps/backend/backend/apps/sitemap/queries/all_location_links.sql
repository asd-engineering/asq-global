-- Fetch all active venue, space and organisation links

select  concat('customer/venue', v.venue_url) as url, v.ts_created, v.ts_updated
from    venue v
where   v.is_active is true
union
select  concat('customer/space', s.space_url) as url, s.ts_created, s.ts_updated
from    space s
where   s.is_active is true
union
select  concat('organisation', c.slug) as url, c.ts_created, c.ts_updated
from    collection c
where   c.has_public_page is true;
