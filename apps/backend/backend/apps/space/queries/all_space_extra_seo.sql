select  sse.space_id
,       sse.title
,       sse.description
,       upper(sse.language) as language
from    space_seo_extra sse
where   :where;
