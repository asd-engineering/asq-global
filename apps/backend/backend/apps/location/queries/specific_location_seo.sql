select  cs.city_id as location_id
,       cs.h1
,       cs.h2
,       cs.description
,       cs.meta_title
,       cs.meta_description
,       upper(cs.language) as language
from    city_seo cs
where   :where;
