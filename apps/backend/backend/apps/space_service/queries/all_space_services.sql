-- Retrieves all `venue_service` space services records related to specified `space_id`

select  vs.venue_id
,       svs.space_id
,       svs.label_id
,       svs.is_present_in_space
,       vs.venue_service_id
,       vs.system_service_id
,       case when :only_advertised_prices is false then vs.price
        else vs.price::float * (100 + o.service_fee::float) / 100 end price
,       vs.vat_rate
,       vs.description
,       vs.is_inventory_enabled
,       vs.is_on_demand
,       vs.is_enabled
,       vs.max_inventory
,       vs.venue_service_order_type
,       coalesce(vs.is_mandatory, false) as is_mandatory
,       ss.is_inventory_allowed
,       ss.is_vendor_manageable
,       ss.is_venue
,       ss.is_always_on_demand
,       ss.allow_on_demand
,       ss.expect_quantity
,       ss.is_space
,       ss.system_service_name
,       ss.system_service_type
,       ss.order_type
from    space_venue_service svs
join    venue_service vs using (venue_service_id)
join    system_service ss on vs.system_service_id = ss.system_service_id
join    venue v on vs.venue_id = v.venue_id
join    organisation o on v.organisation_id = o.organisation_id
where   (select check_if_space_exists (:space_id))
and     svs.space_id = :space_id
and     ss.is_space = true;
