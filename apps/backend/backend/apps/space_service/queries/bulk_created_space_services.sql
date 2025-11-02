-- Inserts `venue_service` and `space_venue_service` records with specified values

with _prepared_services(:values__names) as (values :values)
, _inserted_venue_services as (
    insert into venue_service(
        venue_id
    ,   system_service_id
    ,   price
    ,   vat_rate
    ,   description
    ,   is_inventory_enabled
    ,   is_on_demand
    ,   is_enabled
    ,   max_inventory
    ,   venue_service_order_type
    )
    select  coalesce(:venue_id, (select s.venue_id from "space" s where s.space_id = ps.space_id))
    ,       ps.system_service_id
    ,       ps.price
    ,       ps.vat_rate
    ,       ps.description
    ,       coalesce(ps.is_inventory_enabled, false)
    ,       coalesce(ps.is_on_demand, false)
    ,       true -- added service must be enabled in the inventory by default
    ,       ps.max_inventory
            -- get order_type from input or fetch from system_service table
    ,       coalesce(
                ps.venue_service_order_type
            ,   (select ss.order_type from system_service ss where ss.system_service_id = ps.system_service_id)
            )
    from    _prepared_services ps
    on conflict (venue_id, system_service_id)
    do update
    set     price = coalesce(excluded.price, venue_service.price)
    ,       vat_rate = coalesce(excluded.vat_rate, venue_service.vat_rate)
    ,       description = coalesce(excluded.description, venue_service.description)
    ,       is_inventory_enabled = coalesce(excluded.is_inventory_enabled, venue_service.is_inventory_enabled, false)
    ,       is_on_demand = coalesce(excluded.is_on_demand, venue_service.is_on_demand, false)
    ,       is_enabled = true
    ,       max_inventory = coalesce(excluded.max_inventory, venue_service.max_inventory)
    ,       venue_service_order_type = coalesce(excluded.venue_service_order_type, venue_service.venue_service_order_type)
    ,       ts_updated = now()
    returning *
),
_inserted_space_venue_services as (
    insert  into space_venue_service(space_id, venue_service_id, label_id, is_present_in_space)
    select  distinct ps.space_id
    ,       ivs.venue_service_id
    ,       ps.label_id
    ,       coalesce(ps.is_present_in_space, true)
    from    _prepared_services ps
    join    _inserted_venue_services ivs using(system_service_id)
    on conflict (space_id, venue_service_id)
    do update
    set     ts_updated = now() at time zone 'utc'
returning   *
)
select  isvs.space_id
,       isvs.label_id
,       isvs.venue_service_id
,       isvs.is_present_in_space
,       ivs.venue_id
,       ivs.system_service_id
,       ivs.price
,       ivs.vat_rate
,       ivs.description
,       ivs.is_inventory_enabled
,       ivs.is_on_demand
,       ivs.is_enabled
,       ivs.is_mandatory
,       ivs.max_inventory
,       ivs.venue_service_order_type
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
from    _inserted_space_venue_services isvs
join    _inserted_venue_services ivs on isvs.venue_service_id = ivs.venue_service_id
join    system_service ss on ss.system_service_id = ivs.system_service_id;
