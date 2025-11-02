with inserted_user_notification_preferences as (
    insert into rel_account_event(account_id, event_id, is_enabled)
    select  a.account_id
    ,       e.event_id
    ,       true
    from    account a
    ,       "event" e
    where   e.event_name not in (
                'admin_added',
                'admin_removed',
                'email_token_generated',
                'offer_accepted',
                'payout_failure',
                'phone_verification',
                'signup_email_verification',
                'team_membership_invitation',
                'welcome_email'
            )
    and     a.account_id = :account_id
    returning *
)
select  rae.account_id
,       rae.event_id
,       e.event_name
,       e.email
,       e.sms
,       rae.is_enabled
from    inserted_user_notification_preferences rae
join    "event" e on e.event_id = rae.event_id;
