-- Retrieves all `space_category` records with specified `space_id`

select  sc.space_id
,       sc.category_id
,       sc.has_mandatory
,       c.category_name
,       c.category_description
,       c.category_json
from    space_category sc
join    category c on sc.category_id = c.category_id
left join category_label cl on c.category_id = cl.category_id
where   sc.space_id = :space_id
and     (select check_if_space_exists (:space_id));
