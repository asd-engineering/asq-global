select  ss.space_id
,       ss.h1
,       ss.h2
,       ss.description
,       ss.meta_title
,       ss.meta_description
,       upper(ss.language) as language
from    space_seo ss
where   :where;
