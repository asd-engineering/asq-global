with _created_collection as (
    insert into collection(collection_name, promo_text, about_us, website, has_public_page)
    select      v.collection_name
    ,           jsonb_build_object(
                    'nl', coalesce(v.promo_text, ''),
                    'en', ''
                )
    ,           jsonb_build_object(
                    'nl', coalesce(v.about_us, ''),
                    'en', ''
                )
    ,           v.website
    ,           v.has_public_page
    from        (values :values) as v (:values__names)
    returning   *
),
_inserted_organisation_collection as (
    insert into rel_organisation_collection(organisation_id, collection_id)
    select  :organisation_id
    ,       c.collection_id
    from    _created_collection c
)
select      c.collection_id
,           c.collection_name
,           i.image_id
,           c.slug
,           c.promo_text -> lower(:locale) as promo_text
,           c.about_us -> lower(:locale) as about_us
,           c.website
,           c.has_public_page
from        _created_collection c
left join   image i on i.entity_id = c.collection_id and i.entity_type = 'ORGANISATION'::imageentitytypes;
