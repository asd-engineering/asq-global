-- Update status of the specific `order_item` records

with updated_order_items as (
    update      order_item as oi
    set         order_item_status = coalesce(:order_item_status, oi.order_item_status)
    ,           ts_updated = now()
    where       oi.order_id = :order_id
    returning   *
)
select  oi.*
,       s.internal_name as space_name
,       c.configuration_type as configuration_name
,       sc.max_guests
,       ss.system_service_name as service_name
from    updated_order_items oi
join	booking b on b.booking_id = oi.booking_id
join 	"space" s on s.space_id = b.space_id
left join configuration c on c.configuration_id = oi.reference_id
and     oi.order_item_type = 'CONFIGURATION'::bookingorderitemtypes
left join space_configuration sc on sc.configuration_id = c.configuration_id
and     sc.space_id = s.space_id
left join system_service ss on ss.system_service_id = oi.reference_id
and     oi.order_item_type = 'SERVICE'::bookingorderitemtypes;
