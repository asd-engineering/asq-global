-- Update booking, order and order items statuses`

with _updated_booking as (
    update      booking b
    set         booking_status = 'DECLINED'::bookingstatuses
    ,           cancellation_reason = :cancellation_reason
    ,           booking_meta = jsonb_set(booking_meta::jsonb, '{is_opted_out}', to_jsonb(:opted_out_as_prospect))
    ,           is_deleted = case when b.is_on_change_mode and b.origin_id is not null then true else b.is_deleted end
    ,           is_on_change_mode = false
    ,           ts_updated = now()
    where       b.booking_id = :booking_id
    and         b.booking_status is distinct from 'DECLINED'
    returning   b.*
),
_updated_order_items as (
    update      order_item oi
    set         order_item_status = 'DECLINED'::orderitemstatuses
    ,           ts_updated = now()
    where       oi.booking_id = :booking_id
    and         oi.order_item_status is distinct from 'DECLINED'
),
_updated_order as (
    update      "order" o
    set         order_status = 'DECLINED'::orderstatuses
    ,           order_state = :order_state
    ,           ts_host_decline_action = now()
    ,           ts_updated = now()
    where       o.booking_id = :booking_id
    and         o.order_status is distinct from 'DECLINED'
),
_deactivated_space as (
    update      "space" s
    set         is_active = false
    ,           ts_updated = now()
    from        _updated_booking b
    where       s.space_id = b.space_id
    and         :opted_out_as_prospect = true
)
select  b.*
from    _updated_booking b;
