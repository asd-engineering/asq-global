with all_regions as (
    select  sr.seo_region_id as seo_entity_id
    ,       sr.seo_region_name -> coalesce(:locale, 'nl') as seo_entity_name
    ,       sr.seo_region_description -> coalesce(:locale, 'nl') as seo_entity_description
    ,       sr.seo_region_slug as seo_entity_slug
    ,       sr.counter
    ,       sr.latitude
    ,       sr.longitude
    ,       'REGION'::seo_entity_type as seo_entity_type
    from    seo_region sr
    where   :where
    order by sr.counter desc, sr.seo_region_name
)
select  array_to_json(array_remove(array_agg(asr.*), null)) as result
,       ceil(t.total_records::decimal / :size) as total_pages
from    (
            table  all_regions
            limit  :size
            offset case when :size is not null then (:page - 1) * :size else :size end
        ) asr
right join (select count(*) from all_regions) t(total_records) on true
group by t.total_records;
