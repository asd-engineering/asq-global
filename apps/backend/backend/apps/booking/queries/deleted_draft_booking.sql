-- Set `is_deleted` flag to `true` for the booking with provided ID (+ all related items and order)

with draft_booking as (
    select  b.*
    from    booking b
    join    rel_booking_account rba on b.booking_id = rba.booking_id
    join    "order" o on b.booking_id = o.booking_id
    join    order_item oi on b.booking_id = oi.booking_id
    where   b.booking_id = :booking_id
    and     rba.account_id = :account_id
    and     b.booking_status = 'DRAFT'::bookingstatuses
),
updated_booking as (
    update  booking b
    set     is_deleted = true
    ,       is_visible = false
    ,       can_be_edited = false
    ,       ts_updated = now()
    where   b.booking_id = (select booking_id from draft_booking limit 1)
    returning b.*
),
updated_order_items as (
    update  order_item oi
    set     is_deleted = true
    ,       ts_updated = now()
    where   oi.booking_id = (select booking_id from draft_booking limit 1)
    and     oi.order_item_status = 'DRAFT'::orderitemstatuses
),
updated_order as (
    update  "order" o
    set     is_deleted = true
    ,       ts_updated = now()
    where   o.booking_id = (select booking_id from draft_booking limit 1)
    and     o.order_status = 'DRAFT'::orderstatuses
)
select  b.booking_id
,       b.venue_id
,       b.space_id
,       b.week_number
,       b.day_number
,       b.booking_start as slot_start
,       b.booking_end as slot_end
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
,       b.booking_meta
from    updated_booking b;
