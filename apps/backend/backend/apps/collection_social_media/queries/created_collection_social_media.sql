with _created as (
    insert into rel_collection_social_media(collection_id, social_media_id, social_media_link)
    select      :collection_id
    ,           v.social_media_id
    ,           v.social_media_link
    from        (values :values) as v(social_media_id, social_media_link)
    on conflict (collection_id, social_media_id)
    do          update
    set         social_media_link = excluded.social_media_link
    ,           ts_updated = now()
    returning 	*
)
select  sm.social_media_id
,       sm.social_media_name
,       sml.label_id
,       rcsm.social_media_link
from    _created rcsm
join	social_media sm on rcsm.social_media_id = sm.social_media_id
join    social_media_label sml on sm.social_media_id = sml.social_media_id
join    collection c on rcsm.collection_id = c.collection_id
where   c.collection_id = :collection_id;
