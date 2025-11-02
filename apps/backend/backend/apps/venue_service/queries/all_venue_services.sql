-- Retrieves all venue service records related to specified venue ID

select  vs.venue_id
,       vs.venue_service_id
,       vs.system_service_id
,       ss.system_service_name
,       ss.system_service_type
,       vs.price
,       vs.vat_rate
,       vs.description
,       vs.is_inventory_enabled
,       vs.is_on_demand
,       vs.is_enabled
,       coalesce(vs.max_inventory, 0) as max_inventory
,       vs.venue_service_order_type
,       coalesce(vs.is_mandatory, false) as is_mandatory
,       ss.is_inventory_allowed
,       ss.is_vendor_manageable
,       ss.is_venue
,       ss.is_always_on_demand
,       ss.allow_on_demand
,       ss.expect_quantity
,       ss.is_space
,       ss.order_type
from    venue_service vs
join    system_service ss on vs.system_service_id = ss.system_service_id
where   (select  check_if_venue_exists (:venue_id))
and     vs.venue_id = :venue_id
and     ss.is_venue = true;
