-- Retrieves all `venue_service` records that are already attached to the spaces
-- of the venue with provided `venue_id`
-- both with `system_service` records that aren't already attached to any venue space

select  vs.system_service_id
,       vs.venue_id
,       vs.venue_service_id
,       vs.price
,       vs.vat_rate
,       vs.description
,       vs.is_inventory_enabled
,       vs.is_on_demand
,       vs.is_enabled
,       vs.max_inventory
,       vs.venue_service_order_type
,       ss.system_service_name
,       ss.is_always_on_demand
,       coalesce(vs.is_mandatory, false) as is_mandatory
,       ss.allow_on_demand
,       ss.is_vendor_manageable
,       ss.is_inventory_allowed
,       ss.expect_quantity
,       ss.system_service_type
,       ss.order_type
from    venue_service vs
join    system_service ss using (system_service_id)
where   venue_id = :venue_id
and     (select check_if_venue_exists (:venue_id))
union   all
select  ss2.system_service_id
,       null as venue_id
,       null as venue_service_id
,       null as price
,       null as vat_rate
,       ss2.description
,       false as is_inventory_enabled
,       null as is_on_demand
,       true as is_enabled
,       0 as max_inventory
,       case when ss2.order_type = 'PER_ITEM_OR_PER_HOUR'::orderitemtypes then 'PER_ITEM'::orderitemtypes
        else ss2.order_type end venue_service_order_type
,       ss2.system_service_name
,       ss2.is_always_on_demand
,       false as is_mandatory
,       ss2.allow_on_demand
,       ss2.is_vendor_manageable
,       ss2.is_inventory_allowed
,       ss2.expect_quantity
,       ss2.system_service_type
,       ss2.order_type
from    system_service ss2
where   is_space is true
and     exists (select venue_id from venue where venue_id = :venue_id);
