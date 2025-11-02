-- Update space calendar access tokens

update  space_calendar_access sca
set     access_token = :access_token
,       refresh_token = :refresh_token
,       token_expiration = :token_expiration
,       ts_updated = now()
where   sca.space_calendar_access_id = :space_calendar_access_id;
