-- Update `booking` record with specified `values`

with _prepared_booking_fields(:values__names) as (
    values :values
)
update      booking b
set         is_reservation_extended = coalesce(p.is_reservation_extended::boolean, b.is_reservation_extended)
,           reservation_time = b.reservation_time + p.renewal_time
,           ts_reservation_end = coalesce(
                (b.ts_reservation_end + interval '1 minute' * p.renewal_time::int)
            ,   b.ts_reservation_end
            )
,           is_on_dispute = coalesce(p.is_on_dispute::boolean, b.is_on_dispute)
,           is_visible = coalesce(p.is_visible::boolean, b.is_visible)
,           ts_updated = now()
from        _prepared_booking_fields p
where       b.booking_id = :booking_id
returning   b.booking_id
,           b.venue_id
,           b.space_id
,           b.week_number
,           b.day_number
,           b.booking_start as slot_start
,           b.booking_end as slot_end
,           b.slot_start as tech_slot_start
,           b.slot_end as tech_slot_end
,           b.attendees
,           b.reservation_time
,           b.order_cancellation_time
,           b.ts_reservation_end
,           b.is_reservation_extended
,           b.is_on_dispute
,           b.is_discount_applied
,           b.is_afterpay_requested
,           b.offer_validity_time
,           b.meeting_name
,           b.meeting_description
,           b.booking_status
,           b.booking_type
,           b.is_visible
,           b.booking_meta;
