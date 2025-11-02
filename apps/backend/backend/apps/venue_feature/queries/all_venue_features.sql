-- Retrieve all `venue_feature` records with specified `venue_id`

select  vf.venue_id
,       vf.feature_id
,       f.feature_type
,       f.feature_name
,       f.description
from    venue_feature vf
join    venue v on vf.venue_id = v.venue_id
join    feature f on vf.feature_id = f.feature_id
where   (select check_if_venue_exists (:venue_id))
and     vf.venue_id = :venue_id;
