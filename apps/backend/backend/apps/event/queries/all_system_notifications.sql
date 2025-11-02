select  e.event_id
,       e.event_name
,       e.event_type
,       e.email
,       e.sms
,       e.event_scope
,       e.is_vendor
,       e.is_booker
,       e.is_editable
from    "event" e
where   e.event_name not in (
            'admin_added',
            'admin_removed',
            'email_token_generated',
            'offer_accepted',
            'payout_failure',
            'phone_verification',
            'prospect_request_approved_for_guest',
            'prospect_request_approved_for_host',
            'prospect_request_created_for_customer',
            'prospect_request_created_for_host',
            'prospect_request_unsubscribed_for_host',
            'signup_email_verification',
            'team_membership_invitation',
            'welcome_email'
        );
