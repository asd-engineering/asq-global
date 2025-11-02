-- Inserts a new `venue_service` record if it does not exist and returns the
-- venue service ID

with _inserted_venue_service as (
    insert into venue_service (
        venue_id
    ,   system_service_id
    ,   price
    ,   vat_rate
    ,   venue_service_order_type
    )
    select  :venue_id
    ,       :system_service_id
    ,       0.0::decimal
    ,       0::int
    ,       (
                select  ss.order_type
                from    system_service as ss
                where   ss.system_service_id = :system_service_id
            )::orderitemtypes
    on conflict (venue_id, system_service_id) do nothing
    returning   venue_service_id
)
select  venue_service_id
from    venue_service
where   venue_id = :venue_id and system_service_id = :system_service_id
union all
select  venue_service_id
from    _inserted_venue_service;
