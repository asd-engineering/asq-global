-- Retrieve all `tag` records

select  t.tag_id
,       t.importance
,       tt.nl
,       tt.en
from    tag t
join    tag_translation tt on t.tag_id = tt.tag_id;
