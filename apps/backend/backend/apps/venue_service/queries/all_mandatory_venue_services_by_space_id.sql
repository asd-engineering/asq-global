-- Retrieves all venue service records related to specified venue ID with `is_mandatory` true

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
,       svs.space_id
from    venue_service vs
join    system_service ss on vs.system_service_id = ss.system_service_id
left join space_venue_service svs on vs.venue_service_id = svs.venue_service_id
where   vs.venue_id = (
            select  v.venue_id
            from    "space" s
            join    venue v on v.venue_id = s.venue_id
            where   s.space_id = :space_id
        )
and     vs.is_mandatory is true
and     vs.is_enabled is true;
