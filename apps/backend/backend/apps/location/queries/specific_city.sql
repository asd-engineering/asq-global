select  sc.seo_city_id as seo_entity_id
,       sc.seo_city_name -> coalesce(:locale, 'nl') as seo_entity_name
,       sc.seo_city_slug as seo_entity_slug
,       sc.counter
,       sc.latitude
,       sc.longitude
,       'CITY'::seo_entity_type as seo_entity_type
,       sc.video_url
,       sr.seo_region_name -> coalesce(:locale, 'nl') as seo_region_name
from    seo_city sc
join    seo_region sr on sc.seo_region_id = sr.seo_region_id
left join geo g on sc.seo_city_id = g.seo_city_id
where   :where;
