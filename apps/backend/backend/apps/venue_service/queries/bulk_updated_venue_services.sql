-- Updates `venue_service` records with specified values

with _updated as (
    update      venue_service vs
    set         price = coalesce(v.price::decimal, vs.price)
    ,           vat_rate = coalesce(v.vat_rate::int, vs.vat_rate)
    ,           is_inventory_enabled = coalesce(v.is_inventory_enabled::boolean, vs.is_inventory_enabled)
    ,           is_enabled = coalesce(v.is_enabled::boolean, vs.is_enabled)
    ,           is_on_demand = coalesce(v.is_on_demand::boolean, vs.is_on_demand)
    ,           max_inventory = coalesce(v.max_inventory::int, vs.max_inventory)
    ,           venue_service_order_type = coalesce(v.venue_service_order_type::orderitemtypes, vs.venue_service_order_type)
    ,           ts_updated = now()
    from        (values :values) as v (:values__names)
    where       vs.venue_service_id = v.venue_service_id::int
    returning   vs.*
)
select  u.venue_id
,       u.venue_service_id
,       u.system_service_id
,       u.price
,       u.vat_rate
,       u.description
,       u.is_inventory_enabled
,       u.is_on_demand
,       u.is_enabled
,       u.is_mandatory
,       u.max_inventory
,       u.venue_service_order_type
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
from    _updated u
join    system_service ss on u.system_service_id = ss.system_service_id;
