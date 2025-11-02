-- Retrieve `space_calendar` records

select      sc.space_calendar_id
,           sc.space_id
,           sc.calendar_id
,           sc.calendar_name
,           sc.is_deleted as calendar_deleted
,           sc.is_synchronized
,           sc.is_new
,           sc.space_calendar_access_id
,           sc.ts_updated as ts_last_sync
,           sca.account_id
,           sca.profile_id
,           sca.provider_name
,           s.space_name
,           a.locale as profile_locale
from        space_calendar sc
join        space_calendar_access sca on sc.space_calendar_access_id = sca.space_calendar_access_id
and         sc.space_id = sca.space_id
join        "space" s on sc.space_id = s.space_id
join        account a on sca.account_id = a.account_id
:left_join
where       :where
:order_by;
