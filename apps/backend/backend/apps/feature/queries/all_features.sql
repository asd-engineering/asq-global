-- Retrieves all `feature` records with specified `feature_type`

select  f.feature_id
,       f.feature_type
,       f.feature_name
,       f.description
from    feature f
where   f.feature_type = coalesce(:feature_type, f.feature_type);
