-- Inserts or updates (on conflict) `space_category` records

with _inserted as (
    insert into space_configuration (:values__names)
    values      :values
    on conflict (space_id, configuration_id)
    do update
    set         is_default = excluded.is_default
    ,           configuration_price = excluded.configuration_price
    ,           min_guests = excluded.min_guests
    ,           max_guests = excluded.max_guests
    ,           ts_updated = now()
    returning   space_id
    ,           configuration_id
    ,           is_default
    ,           configuration_price
    ,           min_guests
    ,           max_guests
)
select  i.*
,       c.configuration_type
from    _inserted i
join    "configuration" c on i.configuration_id = c.configuration_id;
