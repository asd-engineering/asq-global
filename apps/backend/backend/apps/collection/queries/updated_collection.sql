with _updated_collection as (
    update      collection c
    set         about_us = (
                    case
                    when v.about_us is not null
                    then jsonb_build_object(
                        'nl', v.about_us,
                        'en', v.about_us
                    )
                    else c.about_us
                    end
                )
    ,           promo_text = (
                    case
                    when v.promo_text is not null
                    then jsonb_build_object(
                        'nl', v.promo_text,
                        'en', v.promo_text
                    )
                    else c.promo_text
                    end
                )
    ,           website = v.website
    ,           has_public_page = v.has_public_page
    ,           collection_name = coalesce(v.collection_name, c.collection_name)
    ,           ts_updated = now()
    from        (values :values) as v (:values__names)
    where       c.collection_id = :collection_id
    returning   c.*
)
select  c.collection_id
,       c.collection_name
,       i.image_id
,       c.slug
,       c.promo_text -> lower(:locale) as promo_text
,       c.about_us -> lower(:locale) as about_us
,       c.website
,       c.has_public_page
from    _updated_collection c
left join image i on i.entity_id = c.collection_id and i.entity_type = 'ORGANISATION'::imageentitytypes;
