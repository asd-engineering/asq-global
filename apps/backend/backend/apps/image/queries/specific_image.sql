-- Retrieves `image` record with specified `where` clause

select  i.image_id
,       i.entity_id
,       i.entity_type
,       i.image_url
,       i."order"
from    image i
where   :where;
