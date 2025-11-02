-- Retrieve all active `booking` records by specified `space_id`
-- Get only reserves, upcoming bookings and passed bookings

select  b.booking_id
,       b.space_id
,       b.slot_start
,       b.slot_end
,       b.attendees
,       b.reservation_time
,       b.ts_reservation_end
,       b.is_reservation_extended
,       b.meeting_name
,       b.meeting_description
,       b.booking_status
,       b.booking_type
,       b.is_visible
,       b.is_afterpay_requested
,       b.booking_hash
from    booking as b
where   b.space_id = :space_id
and     b.booking_status in ('PENDING', 'PAID', 'PASSED');
