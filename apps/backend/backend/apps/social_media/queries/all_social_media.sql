-- Retrieves all `social_media` records

select  sm.social_media_id
,       sm.social_media_name
,       sml.label_id
from    social_media sm
join    social_media_label sml on sm.social_media_id = sml.social_media_id;
