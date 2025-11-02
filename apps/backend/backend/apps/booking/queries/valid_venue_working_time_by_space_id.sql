-- Returns `true` if the provided booking slots fall into the venue business hours
-- OR
-- if they don't but the venue is opened manually by the vendor for the selected time

select  true
from    working_time wt
join    venue v on wt.venue_id = v.venue_id
join    "space" s on v.venue_id = s.venue_id
where   s.space_id = :space_id
and     wt.week_day = (select extract(isodow from :booking_start))
and     (extract(hour from :booking_start) * 60) + (extract(minute from :booking_start)) >= wt.open_time
and     (extract(hour from :booking_end) * 60) + (extract(minute from :booking_end)) <= wt.close_time
union
select  true
from    space_availability sa
join    "space" s on sa.space_id = s.space_id
join    venue v on s.venue_id = v.venue_id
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
            ,   '[]'
            )
        )
and     sa.is_opened is true;
