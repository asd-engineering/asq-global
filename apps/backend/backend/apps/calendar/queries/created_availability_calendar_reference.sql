-- Insert rel_availability_calendar records

with _inserted_records as (
    insert into rel_space_availability_calendar (:values__names)
    values :values
    on conflict (space_availability_id, calendar_id)
    do update
    set ts_updated = now()
    returning   space_availability_id
)
select  sa.*
from    space_availability sa
join    _inserted_records i on i.space_availability_id = sa.space_availability_id;
