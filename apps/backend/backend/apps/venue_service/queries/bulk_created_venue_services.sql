-- Inserts `venue_service` records with specified values

with _prepared_venue_services (:values__names) as (values :values)
, _inserted_venue_services as (
    insert into venue_service(venue_id, :values__names, is_enabled)
    select      :venue_id
    ,           p.system_service_id
    ,           p.price
    ,           p.vat_rate
    ,           p.description
    ,           p.is_inventory_enabled
    ,           p.is_on_demand
    ,           p.max_inventory
                -- if order_type is not in the input fetch it from system_service table
    ,           coalesce(
                    p.venue_service_order_type
                ,   (select ss.order_type from system_service ss where ss.system_service_id = p.system_service_id)
                )
    ,           true  -- added service must be enabled in the inventory by default
    from        _prepared_venue_services p
    on conflict (venue_id, system_service_id)
    do
    update
    set         price = coalesce(excluded.price, venue_service.price)
    ,           vat_rate = coalesce(excluded.vat_rate, venue_service.vat_rate)
    ,           description = coalesce(excluded.description, venue_service.description)
    ,           is_inventory_enabled = coalesce(excluded.is_inventory_enabled, venue_service.is_inventory_enabled)
    ,           is_on_demand = coalesce(excluded.is_on_demand, venue_service.is_on_demand)
    ,           is_enabled = true
    ,           max_inventory = coalesce(excluded.max_inventory, venue_service.max_inventory)
    ,           venue_service_order_type = coalesce(excluded.venue_service_order_type, venue_service.venue_service_order_type)
    ,           ts_updated = now()
    returning   *
)
select  i.venue_id
,       i.venue_service_id
,       i.system_service_id
,       i.price
,       i.vat_rate
,       i.description
,       i.is_inventory_enabled
,       i.is_on_demand
,       i.is_enabled
,       i.max_inventory
,       i.is_mandatory
,       i.venue_service_order_type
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
from    _inserted_venue_services i
join    system_service ss on i.system_service_id = ss.system_service_id;
