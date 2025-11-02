-- Check if dispute opening is allowed for a booking with provided ID

select      -- first check the status is PASSED
            b.booking_status = 'PASSED'::bookingstatuses as has_valid_status
            -- then check the dispute opening deadline is valid
,           o.ts_order_dispute_dl at time zone 'utc' > now() at time zone 'utc' as is_deadline_valid
from        booking b
join        "order" o on b.booking_id = o.booking_id
where       b.booking_id = :booking_id;
