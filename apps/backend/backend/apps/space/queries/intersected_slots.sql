-- Fetch all intersected slots

select  distinct sa.space_availability_id
,       sa.space_id
,       sa.slot_from at time zone :timezone as slot_from
,       sa.slot_to at time zone :timezone as slot_to
,       sa.is_opened
from    space_availability sa
join    "space" s on s.space_id = sa.space_id
where   sa.space_id in :space_ids
and     tstzrange(
            sa.slot_from at time zone :timezone
        ,   sa.slot_to at time zone :timezone
        ,   '[]'
        )
        && tstzrange(
            :slot_from
        ,   :slot_to
        ,   '[]'
        );
