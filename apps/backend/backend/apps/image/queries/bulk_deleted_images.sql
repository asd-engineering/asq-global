with _remaining_entity_images as (
	select  count(1) as remaining_images
	from	image i
	where   i.entity_id = :entity_id
	and     i.entity_type = :entity_type
),
_deleted_images as (
	delete from image
	where       :where
	and         entity_id = :entity_id
	and         entity_type = :entity_type
	returning   image_id, image_url
)
select	di.image_id, di.image_url, ri.remaining_images
from	_deleted_images di
,		_remaining_entity_images ri;
