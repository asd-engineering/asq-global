with _deleted_all_space_features as (
    delete from space_feature
    where       space_id = :space_id
),
_inserted_space_features as (
    insert into space_feature (space_id, feature_id)
    select  :space_id,
            f.feature_id
    from    "feature" f
    where   :where
    and     check_if_space_exists(:space_id)
    on conflict (space_id, feature_id)
    do update
    set ts_updated = now()
    returning *
)
select  i.space_id
,       i.feature_id
,       f.feature_type
,       f.feature_name
,       f.description
from    _inserted_space_features i
join    feature f on i.feature_id = f.feature_id;
