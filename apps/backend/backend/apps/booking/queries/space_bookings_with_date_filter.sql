-- Retrieves all `booking` records

select  b.booking_id
,       b.venue_id
,       b.space_id
,       b.week_number
,       b.day_number
,       b.slot_start
,       b.slot_end
,       b.attendees
,       b.reservation_time
,       b.ts_reservation_end
,       b.is_reservation_extended
,       b.is_on_dispute
,       b.is_discount_applied
,       b.is_afterpay_requested
,       b.offer_validity_time
,       b.meeting_name
,       b.meeting_description
,       b.booking_status
,       b.booking_type
,       b.cancellation_reason
,       b.is_visible
,       b.booking_meta
from    booking as b
where   :where
and     (b.week_number = :week or extract(month from b.slot_end at time zone 'utc') in :months)
