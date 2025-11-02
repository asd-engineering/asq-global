-- Inserts new `space` record

with _insert_space as (
    insert into space (:values__names)
    values      :values
    returning   *
)
select  i.*
,       '{}'::text[] as space_availability
,       v.venue_name
,       o.organisation_name
,       g.address
from    _insert_space i
join    venue v on i.venue_id = v.venue_id
join    geo g on v.geo_id = g.geo_id
join    organisation o on v.organisation_id = o.organisation_id;
