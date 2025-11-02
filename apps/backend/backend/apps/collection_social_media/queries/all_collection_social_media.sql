select  sm.social_media_id
,       sm.social_media_name
,       sml.label_id
,       rcsm.social_media_link
from    social_media sm
join    social_media_label sml on sm.social_media_id = sml.social_media_id
join    rel_collection_social_media rcsm on sm.social_media_id = rcsm.social_media_id
join    collection c on rcsm.collection_id = c.collection_id
where   c.collection_id = :collection_id;
