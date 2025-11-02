-- Insert `space_venue_service` records

with _selected_venue_service_ids as (
    select  vs.venue_service_id
    from    venue_service vs
    join    system_service ss on vs.system_service_id = ss.system_service_id
    join    venue v on vs.venue_id = v.venue_id
    join    "space" s on v.venue_id = s.venue_id
    where   s.space_id = :space_id
    and     ss.is_venue is true  -- select only services of the venue level
),
_inserted_space_venue_services as (
    insert  into space_venue_service(space_id, venue_service_id, label_id, is_present_in_space)
    select  :space_id
    ,       vs.venue_service_id
    ,       :label_id
    ,       true
    from    _selected_venue_service_ids vs
    returning   *
)
select  svs.space_id
,       svs.label_id
,       svs.venue_service_id
,       svs.is_present_in_space
,       vs.venue_id
,       vs.system_service_id
,       vs.price
,       vs.vat_rate
,       vs.description
,       vs.is_inventory_enabled
,       vs.is_on_demand
,       coalesce(vs.is_mandatory, false) as is_mandatory
,       vs.is_enabled
,       vs.max_inventory
,       vs.venue_service_order_type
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
from    _inserted_space_venue_services svs
join    venue_service vs on svs.venue_service_id = vs.venue_service_id
join    system_service ss on ss.system_service_id = vs.system_service_id;
