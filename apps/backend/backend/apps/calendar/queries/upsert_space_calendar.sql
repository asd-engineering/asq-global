-- Upsert `space_calendar` record

with inserted_space_calendar as (
    insert into space_calendar(
        space_id, calendar_id, space_calendar_access_id, calendar_name, is_synchronized, is_new, ts_updated
    )
    select  sca.space_id
    ,       :calendar_id
    ,       sca.space_calendar_access_id
    ,       :calendar_name
    ,       :is_synchronized
    ,       :is_new
    ,       now()
    from    space_calendar_access sca
    where   sca.account_id = :account_id
    and     sca.space_id = :space_id
    on conflict (space_id, calendar_id, space_calendar_access_id)
    do update
    set calendar_name = excluded.calendar_name
    ,   is_synchronized = true
    ,   is_new = excluded.is_new
    ,   ts_updated = now()
    returning   *
)
select  sca.account_id
,       sca.space_id
,       sc.calendar_id
,       sc.calendar_name
,       sca.profile_id
,       sc.is_synchronized
,       sc.is_deleted as calendar_deleted
,       sca.provider_name
,       sc.is_new
,       s.space_name
from    space_calendar_access sca
join    inserted_space_calendar sc on sc.space_calendar_access_id = sca.space_calendar_access_id
join    "space" s on sca.space_id = s.space_id;
