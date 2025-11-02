select  o.total_paid
from    "order" o
join    booking b on o.booking_id = b.booking_id
where   b.booking_id = get_original_booking_id(:booking_id);
