select  sr.seo_region_id as seo_entity_id
,       sr.seo_region_name -> coalesce(:locale, 'nl') as seo_entity_name
,       sr.seo_region_description -> coalesce(:locale, 'nl') as seo_entity_description
,       sr.seo_region_slug as seo_entity_slug
,       sr.counter
,       sr.latitude
,       sr.longitude
,       'REGION'::seo_entity_type as seo_entity_type
from    seo_region sr
left join seo_city sc on sr.seo_region_id = sc.seo_region_id
left join geo g on sc.seo_city_id = g.seo_city_id
where   :where;
