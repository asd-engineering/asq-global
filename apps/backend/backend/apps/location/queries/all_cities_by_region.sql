-- Fetch all SEO cities by the region with provided slug

with all_cities as (
    select  sc.seo_city_id as seo_entity_id
    ,       sc.seo_city_name -> coalesce(:locale, 'nl') as seo_entity_name
    ,       sc.seo_city_slug as seo_entity_slug
    ,       sc.counter
    ,       sc.latitude
    ,       sc.longitude
    ,       'CITY'::seo_entity_type as seo_entity_type
    ,       sr.seo_region_name -> coalesce(:locale, 'nl') as seo_region_name
    from    seo_city sc
    join    seo_region sr on sc.seo_region_id = sr.seo_region_id
    where   :where
    order by sc.counter desc, sc.seo_city_name
)
select  array_to_json(array_remove(array_agg(c.*), null)) as result
,       ceil(t.total_records::decimal / :size) as total_pages
from    (
            table  all_cities
            limit  :size
            offset case when :size is not null then (:page - 1) * :size else :size end
        ) c
right join (select count(*) from all_cities) t(total_records) on true
group by t.total_records;
