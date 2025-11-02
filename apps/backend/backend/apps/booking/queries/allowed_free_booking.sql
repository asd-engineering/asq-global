-- Check if booking with provided ID is allowed to have 100% coupon discount

select      1
from        booking b
join        "space" s on b.space_id = s.space_id
join        venue v on s.venue_id = v.venue_id
left join   coupon cp on cp.venue_id = v.venue_id
or          cp.space_id = s.space_id
where       b.booking_id = :booking_id
and         cp.discount_percentage = 100;
