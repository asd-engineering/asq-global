-- Update `booking` record with specified `values` (meeting information)

with updated_booking as (
    update      booking b
    set         meeting_name = coalesce(:meeting_name, b.meeting_name)
    ,           meeting_description = coalesce(:meeting_description, b.meeting_description)
    ,           booking_status = 'PENDING'::bookingstatuses
    ,           booking_type = (
                    case when :is_afterpay_requested
                    then 'REQUEST'::bookingtypes
                    else b.booking_type
                    end
                )
    ,           is_afterpay_requested = coalesce(:is_afterpay_requested, b.is_afterpay_requested)
    ,           reservation_time = (
                    case when (:is_afterpay_requested)
                    then s.host_approval_th * 60
                    else b.reservation_time
                    end
                )
    ,           ts_reservation_end = (
                    case when (:is_afterpay_requested)
                    then now() + interval '1 hour' * s.host_approval_th
                    else b.ts_reservation_end
                    end
                )
    ,           ts_updated = now()
    from        booking b2
    join        "space" s on b2.space_id = s.space_id
    where       b2.booking_id = :booking_id and b.booking_id = b2.booking_id
    returning   b.*
),
updated_order_items as (
    update      order_item oi
    set         order_item_status = 'PENDING'::orderitemstatuses
    ,           ts_updated = now()
    where       oi.booking_id = :booking_id
    returning   oi.order_id
),
updated_order as (
    update      "order" o
    set         order_status = 'PENDING'::orderstatuses
    ,           order_state = (
                   case when :is_afterpay_requested
                   then 'HOST_APPROVAL'::orderstates
                   else o.order_state
                   end
                )
    ,           ts_host_approval_dl = (
                    case when (:is_afterpay_requested)
                    then now() + interval '1 hour' * s.host_approval_th
                    else o.ts_host_approval_dl
                    end
                )
    ,           order_meta = coalesce(:order_meta::jsonb, o.order_meta)
    ,           ts_updated = now()
    from        "order" o2
    join        booking b on b.booking_id = o2.order_id
    join        "space" s on b.space_id = s.space_id
    where       b.booking_id = :booking_id and o.order_id = o2.order_id
)
select  b.booking_id
,       b.venue_id
,       b.space_id
,       b.week_number
,       b.day_number
,       b.booking_start as slot_start
,       b.booking_end as slot_end
,       b.slot_start as tech_slot_start
,       b.slot_end as tech_slot_end
,       b.attendees
,       b.reservation_time
,       b.order_cancellation_time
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
,       b.is_visible
,       b.booking_hash
,       b.booking_meta
,       b.origin_id
from    updated_booking b;
