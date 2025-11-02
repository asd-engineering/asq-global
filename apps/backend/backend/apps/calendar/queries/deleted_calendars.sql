-- Update calendar records with specified `calendar_id`

with updated_space_calendar as (
    update      space_calendar sc
    set         is_deleted = true
    ,           is_synchronized = false
    where       :where
    returning   *
)
select  sc.calendar_id
,       sc.calendar_name
,       sca.profile_id
,       sc.is_deleted as calendar_deleted
,       sca.account_id
,       sc.space_id
,       sc.is_synchronized
,       sca.provider_name
,       sc.is_new
from    updated_space_calendar sc
join    space_calendar_access sca on sca.space_calendar_access_id = sc.space_calendar_access_id;
