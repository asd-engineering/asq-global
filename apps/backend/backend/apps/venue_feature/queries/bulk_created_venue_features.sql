-- Inserts `venue_feature` records with specified values

with _inserted as (
    insert into venue_feature(:values__names)
    values      :values
    on conflict (venue_id, feature_id)
    do update
    set         ts_updated = now()
    returning   venue_id, feature_id
)
select  i.venue_id
,       i.feature_id
,       f.feature_type
,       f.feature_name
,       f.description
from    _inserted i
join    "feature" f on i.feature_id = f.feature_id
where   f.feature_type = 'VENUE';
