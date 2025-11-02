-- Retrieves all `space_feature` records with specified `space_id`

select      sf.space_id
,           sf.feature_id
,           f.feature_type
,           f.feature_name
,           f.description
from        space_feature sf
left join   feature f on sf.feature_id = f.feature_id
where       (
            select  check_if_space_exists (:space_id::int))
and         sf.space_id = :space_id::int;
