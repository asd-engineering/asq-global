-- Check if space is allowed for deletion
-- Deletion is allowed when the space has no active bookings

select  count(1)
from    booking b
join    "order" o on b.booking_id = o.booking_id
join    "space" s on b.space_id = s.space_id
left join vendor_payout vp on vp.order_id = o.order_id
where   s.space_id = :space_id
and     (
            -- Check if there are any pending bookings
            (b.booking_status = 'PENDING'::bookingstatuses)
            or
            -- Check if there are any active paid upcoming bookings
            (b.booking_status = 'PAID'::bookingstatuses and b.booking_end > now())
            or
            -- Check if there are any pending payouts for the space bookings
            vp.payout_id is not null and o.order_state = 'PAYOUT_PENDING'::orderstates
        )
