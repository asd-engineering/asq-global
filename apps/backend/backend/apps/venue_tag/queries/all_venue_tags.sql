-- Retrieve all `venue_tag` records with specified `venue_id`

select  vt.tag_id
,       t.importance
,       tt.nl
,       tt.en
,       vt.is_active
from    venue_tag vt
join    venue v on vt.venue_id = v.venue_id
join    tag t on vt.tag_id = t.tag_id
join    tag_translation tt on t.tag_id = tt.tag_id
where   v.venue_id = :venue_id
and     vt.is_active is true;
