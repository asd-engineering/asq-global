-- Unlink the calendar (update the `is_synchronized` flag to false)

with updated_space_calendar as (
    update  space_calendar sc
    set     is_synchronized = :is_synchronized
    ,       ts_updated = now()
    from    space_calendar_access sca
    where   sca.space_calendar_access_id = sc.space_calendar_access_id and :where
    returning sc.*
)
select  sc.space_calendar_id
,       sc.space_id
,       sca.account_id
,       sc.is_deleted as calendar_deleted
,       sc.calendar_id
,       sc.calendar_name
,       sca.profile_id
,       sc.is_synchronized
,       sca.provider_name
,       sc.is_new
,       sc.ts_updated as ts_last_sync
from    updated_space_calendar sc
join    space_calendar_access sca on sca.space_calendar_access_id = sc.space_calendar_access_id;
