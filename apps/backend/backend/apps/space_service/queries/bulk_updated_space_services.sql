-- Updates `venue_service` and `space_venue_service` records with specified values

with _prepared_services (:values__names) as (
    values :values
),
_updated_venue_services as (
    update  venue_service vs
    set     price = coalesce(ps.price::decimal, vs.price)
    ,       description = coalesce(ps.description::text, vs.description)
    ,       vat_rate = coalesce(ps.vat_rate::int, vs.vat_rate)
    ,       is_inventory_enabled = coalesce(ps.is_inventory_enabled::boolean, vs.is_inventory_enabled, false)
    ,       is_enabled = coalesce(ps.is_enabled::boolean, vs.is_enabled, false)
    ,       is_on_demand = coalesce(ps.is_on_demand::boolean, vs.is_on_demand, false)
    ,       max_inventory = coalesce(ps.max_inventory::INT, vs.max_inventory)
    ,       venue_service_order_type = coalesce(ps.venue_service_order_type::orderitemtypes, vs.venue_service_order_type)
    ,       ts_updated = now() at time zone 'utc'
    from    _prepared_services ps
    where   vs.venue_service_id = ps.venue_service_id
    returning   vs.*
),
_updated_space_services as (
    update  space_venue_service svs
    set     is_present_in_space = coalesce(ps.is_present_in_space::boolean, svs.is_present_in_space)
    ,       ts_updated = now() at time zone 'utc'
    from    _prepared_services ps
    where   svs.venue_service_id = ps.venue_service_id
    and     svs.space_id = :space_id
    returning svs.*
)
select  uvs.venue_id
,       uvs.venue_service_id
,       uvs.system_service_id
,       uvs.price
,       uvs.vat_rate
,       uvs.description
,       uvs.is_inventory_enabled
,       uvs.is_on_demand
,       uvs.is_mandatory
,       uvs.is_enabled
,       uvs.max_inventory
,       uvs.venue_service_order_type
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
,       uss.space_id
,       uss.label_id
,       uss.is_present_in_space
from    _updated_venue_services uvs
join    system_service ss on uvs.system_service_id = ss.system_service_id
join    _updated_space_services uss on uss.venue_service_id = uvs.venue_service_id;
