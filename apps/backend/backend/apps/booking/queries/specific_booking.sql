-- Retrieves specific `booking` record with specified `booking_id`

select  b.booking_id
,       b.venue_id
,       b.space_id
,       b.week_number
,       b.day_number
,       b.booking_start as slot_start
,       to_char(b.booking_start at time zone :timezone, 'HH24:MI') as start_time
,       b.booking_end as slot_end
,       to_char(b.booking_end at time zone :timezone, 'HH24:MI') as end_time
,       b.slot_start as tech_slot_start
,       b.slot_end as tech_slot_end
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
,       b.booking_hash
,       b.booking_meta
,       b.origin_id
,       b.can_be_edited
,       b.ts_created
from    booking as b
join    "space" s on b.space_id = s.space_id
where   :where;
