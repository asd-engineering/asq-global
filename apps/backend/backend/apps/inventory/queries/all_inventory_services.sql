-- Retrieves all inventory services related to specified venue ID

with _venue_services as (
    select  vs.system_service_id
    ,       vs.venue_service_id
    ,       vs.price
    ,       vs.vat_rate
    ,       vs.description
    ,       vs.max_inventory
    ,       vs.is_enabled
    ,       vs.is_inventory_enabled
    ,       vs.is_on_demand
    ,       vs.venue_service_order_type
    ,       vs.is_mandatory
    ,       array_remove(array_agg(svs.space_id), null) as space_ids
    from    venue_service vs
    left join space_venue_service svs on svs.venue_service_id = vs.venue_service_id
    where   (select check_if_venue_exists(:venue_id))
    and     vs.venue_id = :venue_id
    group by vs.venue_service_id
)
select  ss.system_service_id
,       ss.system_service_name
,       ss.system_service_type
,       _vs.venue_service_id
,       _vs.price
,       _vs.vat_rate
,       case when _vs.venue_service_id is null then ss.description
        else _vs.description
        end as description
,       _vs.max_inventory
,       ss.order_type
,       case when _vs.venue_service_id is not null then _vs.venue_service_order_type
        when _vs.venue_service_id is null
        and ss.order_type != 'PER_ITEM_OR_PER_HOUR'::orderitemtypes then ss.order_type
        else 'PER_ITEM'::orderitemtypes
        end venue_service_order_type
,       _vs.is_enabled
,       _vs.is_inventory_enabled
,       ss.is_inventory_allowed
,       _vs.is_on_demand
,       coalesce(_vs.is_mandatory, false) as is_mandatory
,       coalesce(_vs.space_ids, array[]::int[]) as space_ids
,       ss.is_venue
,       ss.is_space
from    system_service as ss
left join _venue_services as _vs on _vs.system_service_id = ss.system_service_id
order by _vs.is_enabled desc nulls last
,        ss.system_service_name
limit   :size
offset  case when :size is not null then (:page - 1) * :size else :size end;
