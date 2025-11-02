select  cse.city_id
,       cse.title
,       cse.description
,       upper(cse.language) as language
from    city_seo_extra cse
where   :where;
