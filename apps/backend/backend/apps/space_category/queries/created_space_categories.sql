-- Inserts `space_category` records

with inserted as (
insert into space_category (:values__names)
    values  :values
    on      conflict (space_id, category_id)
    do update
    set     ts_updated = now()
    returning space_id, category_id, has_mandatory
)
select  i.space_id
,       i.category_id
,       i.has_mandatory
,       c.category_name
,       c.category_description
,       c.category_json
from    inserted i
join    category c on c.category_id = i.category_id;
