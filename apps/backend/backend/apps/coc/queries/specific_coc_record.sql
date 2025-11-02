-- Retrieves `coc` record with specified `where` clause

select  c.coc_id
,       c.coc
,       c.coc_json
from    coc c
where   :where;
