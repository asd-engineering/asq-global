-- Retrieves all `system_service` records with specified `where` clause

select  ss.system_service_id
,       ss.system_service_name
,       ss.description
,       ss.system_service_type
,       ss.allow_on_demand
,       ss.is_vendor_manageable
,       ss.is_always_on_demand
,       ss.is_inventory_allowed
,       ss.expect_quantity
,       ss.order_type
,       ss.is_venue
,       ss.is_space
,       case when ss.order_type = 'PER_ITEM_OR_PER_HOUR'::orderitemtypes then 'PER_ITEM'::orderitemtypes
        else ss.order_type end venue_service_order_type
from    system_service ss
where   :where
order by ss.system_service_type, ss.system_service_name;
