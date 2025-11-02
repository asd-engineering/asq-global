select  i.image_id
,       i.entity_id
,       i.entity_type
,       i."order"
,       i.image_url
from    image i
where   (:is_exist)
and     :where
order by i."order";
