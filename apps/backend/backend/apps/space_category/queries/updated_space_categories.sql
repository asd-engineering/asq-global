-- Update `space_category` records

-- remove all current categories
with _deleted_space_categories as (
    delete from space_category where space_id = :space_id
),
-- add new categories
_inserted_space_categories as (
    insert into space_category (:values__names)
    values      :values
    on conflict (space_id, category_id)
    do update
    set         has_mandatory = excluded.has_mandatory
    returning   space_id, category_id, has_mandatory
)
select  sc.space_id
,       sc.category_id
,       sc.has_mandatory
,       c.category_name
,       c.category_description
,       c.category_json
from    _inserted_space_categories sc
join    category c on c.category_id = sc.category_id;
