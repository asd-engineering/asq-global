-- Save account calendar tokens

insert into space_calendar_access(
    account_id, space_id, access_token, refresh_token, token_expiration,
    profile_id, provider_name, provider_service
)
select  :account_id, :space_id, :access_token, :refresh_token, :token_expiration, :profile_id,
        :provider_name, :provider_service
on conflict (account_id, space_id)
do update
set access_token = :access_token
,   refresh_token = :refresh_token
,   token_expiration = :token_expiration
,   profile_id = coalesce(:profile_id, excluded.profile_id)
,   provider_name = coalesce(:provider_name, excluded.provider_name)
,   provider_service = coalesce(:provider_service, excluded.provider_service)
,   ts_updated = now();
