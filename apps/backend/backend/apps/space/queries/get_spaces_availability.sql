-- Fetch all the space availability records with provided space IDs

select  sa.*
from    space_availability sa
join    "space" s on s.space_id = sa.space_id and s.space_id in :space_ids
where   sa.slot_from >= now() - interval '1 day'  -- get only future timestamps
and     (
            extract(week from sa.slot_to at time zone 'utc') = :week
            or
            extract(month from sa.slot_to at time zone 'utc') in :months
        )
order by sa.space_availability_id;
