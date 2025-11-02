-- Insert `order_item` records

with _prepared_order_items(:values__names) as (values :values),
_deleted_previous_change_requests as (
    update  order_item oi
    set     order_item_status = 'CANCELLED'::orderitemstatuses
    ,       is_deleted = true
    ,       ts_updated = now()
    where   case when :origin_id is not null then
                oi.booking_id = (
                    select  booking_id
                    from    booking
                    where   booking_id = :origin_id
                    and     origin_id is not null
                    and     booking_status = 'PENDING'::bookingstatuses
                )
            else false end
)
insert into order_item (
        order_id
,       booking_id
,       reference_id
,       order_item_type
,       order_item_price
,       service_fee_rate
,       service_fee
,       vat_rate
,       vat
,       order_item_total
,       discount_rate
,       discount_applied
,       discount
,       quantity
,       order_item_status
,       order_item_description
,       order_item_name
)
select  :order_id
,       :booking_id
,       poi.reference_id
,       poi.order_item_type
,       poi.price
,       :service_fee_rate
,       poi.service_fee
,       poi.vat_rate
,       poi.vat
,       poi.order_item_total
        -- show discount rates only if discount is applied and only for limited range of order items
,       poi.discount_rate
        -- show discount applied flag only for limited range of order items
,       poi.is_pending_for_discount
,       poi.discount
,       poi.quantity
,       poi.order_item_status
,       poi.order_item_description
,       poi.order_item_name
from    _prepared_order_items poi
returning *;
