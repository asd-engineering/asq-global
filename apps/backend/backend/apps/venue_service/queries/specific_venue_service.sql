-- Retrieves the venue service record related to specified venue service ID

select  vs.venue_id
,       vs.venue_service_id
,       vs.system_service_id
,       ss.system_service_name
,       ss.system_service_type
,       vs.description
-- venue service price is shown with the parent organisation service fee included
,       vs.price::float * (100 + o.service_fee::float) / 100 as price
,       vs.price as price_net
,       vs.vat_rate
,       ss.is_venue
,       ss.is_space
,       ss.is_vendor_manageable
,       ss.is_inventory_allowed
,       ss.allow_on_demand
,       ss.is_always_on_demand
,       ss.expect_quantity
,       vs.is_inventory_enabled
,       vs.is_on_demand
,       vs.is_enabled
,       vs.is_mandatory
,       vs.venue_service_order_type
,       vs.max_inventory
,       ss.order_type
from    venue_service as vs
join    system_service as ss on vs.system_service_id = ss.system_service_id
join    venue v on vs.venue_id = v.venue_id
join    organisation o on v.organisation_id = o.organisation_id
where   vs.venue_service_id = :venue_service_id;
