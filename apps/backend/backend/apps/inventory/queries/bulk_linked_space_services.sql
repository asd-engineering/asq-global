-- Updates `venue_service` and `space_venue_service` records with specified values

with _prepared_service (:values__names) as (
    values :values
),
_updated_venue_service as (
    update  venue_service vs
    set     price = coalesce(ps.price, vs.price)
    ,       description = coalesce(ps.description, vs.description)
    ,       vat_rate = coalesce(ps.vat_rate, vs.vat_rate)
    ,       is_enabled = coalesce(ps.is_enabled, vs.is_enabled, false)
    ,       max_inventory = coalesce(ps.max_inventory, vs.max_inventory)
    ,       is_on_demand = coalesce(ps.is_on_demand, vs.is_on_demand, false)
    ,       is_inventory_enabled = coalesce(ps.is_inventory_enabled, vs.is_inventory_enabled, false)
    ,       venue_service_order_type = coalesce(ps.order_type, vs.venue_service_order_type)
    ,       is_mandatory = coalesce(ps.is_mandatory, vs.is_mandatory, false)
    ,       ts_updated = now()
    from    _prepared_service ps
    where   vs.venue_service_id = ps.venue_service_id
    returning   vs.*
),
_remove_old_space_services as (
    delete from space_venue_service svs
    where svs.venue_service_id = (select venue_service_id from _prepared_service ps)
    returning   svs.*
),
_linked_space_services as (
    insert into space_venue_service(space_id, venue_service_id, label_id, is_present_in_space)
    select      s.space_id
    ,           ps.venue_service_id
    ,           ps.label_id
    ,           true
    from        "space" s
    ,           _prepared_service ps
    where       s.space_id in :space_ids_values
    on conflict (space_id, venue_service_id)
    do update
    set         is_present_in_space = true
    ,           ts_updated = now()
    returning   space_venue_service.space_id
)
select      ss.system_service_id
,           ss.system_service_name
,           ss.system_service_type
,           vs.venue_service_id
,           vs.price
,           vs.vat_rate
,           vs.description
,           vs.max_inventory
,           ss.order_type
,           vs.is_enabled
,           vs.is_inventory_enabled
,           vs.venue_service_order_type
,           ss.is_inventory_allowed
,           vs.is_on_demand
,           coalesce(vs.is_mandatory, false) as is_mandatory
,           case when exists(select 1 from _linked_space_services) then (select array_agg(space_id) from _linked_space_services)
			else '{}'::int[] end space_ids
,           ss.is_venue
,           ss.is_space
from        _updated_venue_service vs
inner join  system_service ss on ss.system_service_id = vs.system_service_id;
