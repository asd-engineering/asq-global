-- Retrieves `space_availability` records with specified `space_id`
-- overlapping with the provided booking time slots

select  sa.*
from    space_availability sa
join    "space" s on sa.space_id = s.space_id
where   sa.space_id = :space_id
and     (
            tstzrange(
                :booking_start
            ,   :booking_end
            ,   '[]'
            )
            &&
            tstzrange(
                sa.slot_from at time zone :timezone
            ,   sa.slot_to at time zone :timezone
            ,   '()'  -- lower and upper bounds of the existing records are not taken into consideration
            )
        )
and     sa.is_opened is false;
