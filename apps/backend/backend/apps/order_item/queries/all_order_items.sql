-- Retrieves all `order item` records with specified `booking_id`

select      distinct oi.order_item_id
,           oi.order_id
,           oi.booking_id
,           oi.reference_id
,           oi.order_item_type
,           case when (oi.order_item_type = 'SERVICE') then ss.system_service_name end service_name
,           case when (oi.order_item_type = 'SERVICE') then ss.system_service_type end service_type
,           case when (oi.order_item_type = 'CONFIGURATION') then c.configuration_type end configuration_name
,			case when (oi.order_item_type = 'CONFIGURATION') then sc.max_guests end max_guests
,           case when (oi.order_item_type = 'SPACE') then s.internal_name end space_name
,           oi.payment_id
,           oi.replacement_id
,           oi.order_item_price
,           oi.service_fee_rate
,           oi.service_fee
,           oi.vat_rate
,           oi.vat
,           oi.order_item_total
,           oi.discount_rate
,           oi.discount_applied
,           oi.discount
,           oi.quantity
,           oi.order_item_status
,           oi.order_item_description
,           oi.order_item_name
,           coalesce(vs.is_mandatory, false) as is_mandatory
from        order_item as oi
join        "order" o on oi.order_id = o.order_id
join		booking b on oi.booking_id = b.booking_id
join   		"space" s on s.space_id = b.space_id
join        venue v on s.venue_id = v.venue_id
left join   venue_service vs on vs.system_service_id = oi.reference_id
            and oi.order_item_type = 'SERVICE'::bookingorderitemtypes
            and vs.venue_id = v.venue_id
left join   system_service ss on ss.system_service_id = vs.system_service_id
left join   configuration c on c.configuration_id = oi.reference_id
            and oi.order_item_type = 'CONFIGURATION'::bookingorderitemtypes
left join   space_configuration sc on sc.configuration_id = c.configuration_id
            and sc.space_id = s.space_id
left join   invoice i on o.order_id = i.order_id
where       :where;
