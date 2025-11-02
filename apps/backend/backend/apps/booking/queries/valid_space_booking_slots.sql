-- Retrieves `booking` records with specified `space_id`
-- overlapping with the provided booking time slots
-- && means overlap (have points in common) https://www.postgresql.org/docs/9.3/functions-range.html
-- i.e.
-- input booking_start `2020-10-12 10:00:00` and input booking_end `2020-10-12 12:00:00`
-- creates a range of dates from 2020-10-12 10:00 to 2020-10-12 12:00
-- if this dates range have any common point with the selected booking slots
-- then the ranges are considered as overlapped which means the booking request must be denied

select      b.booking_id
from        booking b
join        "space" s on b.space_id = s.space_id
where       tstzrange(
                :booking_start
            ,   :booking_end
            ,   '[]'
            )
            &&
            tstzrange(
                b.slot_start at time zone :timezone
            ,   b.slot_end at time zone :timezone
            ,   '()'
            )
and         b.booking_status in ('PAID','PENDING')
and         b.venue_id is null
and         b.space_id = :space_id
and         case when :booking_id is not null then b.booking_id != :booking_id else true end;
