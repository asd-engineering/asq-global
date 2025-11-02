-- Link draft created image records to the entity (space or venue)

with _prepared_images(:values__names) as (
    values :values
)
update      image i
set         entity_id = :entity_id
,           "order" = coalesce(
                p.image_order,
                (
                    select  (coalesce(max(im.order), -1)) + 1
                    from    image im
                    where   im.entity_id = :entity_id
                    and     im.entity_type = :entity_type
                )
            )
,           entity_type = :entity_type
from        _prepared_images p
where       case when :entity_type = 'SPACE' then check_if_space_exists(:entity_id)
            when :entity_type = 'VENUE' then check_if_venue_exists(:entity_id) else true end
and         i.image_id = coalesce(p.image_id, i.image_id)
and         i.entity_type = :entity_type
returning   i.*;
