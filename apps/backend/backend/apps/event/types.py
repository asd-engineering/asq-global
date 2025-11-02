"""
backend.apps.event.types
"""

import enum


class EventTypes(str, enum.Enum):
    """
    Event types
    """

    ACTION = 'ACTION'
    NOTIFICATION = 'NOTIFICATION'
    SYSTEM = 'SYSTEM'


class EventScopes(str, enum.Enum):
    """
    Event scopes
    """

    ADMIN = 'ADMIN'
    AUTHENTICATION = 'AUTHENTICATION'
    BOOKING = 'BOOKING'
    LOCATION = 'LOCATION'


class EventNames(str, enum.Enum):
    """
    Event names
    """

    ADMIN_ADDED = 'admin_added'
    ADMIN_REMOVED = 'admin_removed'
    BOOKING_CANCELED_BY_CUSTOMER = 'booking_cancelled_by_customer'
    BOOKING_CANCELED_BY_CUSTOMER_WITH_REFUND = (
        'booking_cancelled_by_customer_with_refund'
    )
    BOOKING_CANCELED_BY_CUSTOMER_WITHOUT_REFUND = (
        'booking_cancelled_by_customer_without_refund'
    )
    BOOKING_CANCELED_BY_HOST = 'booking_cancelled_by_host'
    BOOKING_EXPIRED = 'booking_expired'
    BOOKING_PASSED = 'booking_passed'
    BOOKING_REFUNDED = 'booking_refunded'
    BOOKING_RESERVATION_IS_EXPIRING = 'booking_reservation_is_expiring'
    BOOKING_REQUEST_APPROVED = 'booking_request_approved'
    BOOKING_REQUEST_CANCELLED = 'booking_request_cancelled'
    BOOKING_REQUEST_CREATED_FOR_CUSTOMER = (
        'booking_request_created_for_customer'
    )
    BOOKING_REQUEST_CREATED_FOR_HOST = 'booking_request_created_for_host'
    BOOKING_REQUEST_DECLINED = 'booking_request_declined'
    BOOKING_REQUEST_EXPIRED_FOR_CUSTOMER = (
        'booking_request_expired_for_customer'
    )
    BOOKING_REQUEST_EXPIRED_FOR_HOST = 'booking_request_expired_for_host'
    BOOKING_UNPAID = 'booking_unpaid'
    CHANGE_REQUEST_CANCELLED_BY_CUSTOMER = (
        'change_request_cancelled_by_customer'
    )
    CHANGE_REQUEST_CANCELLED_BY_HOST = 'change_request_cancelled_by_host'
    CHANGE_REQUEST_CREATED_FOR_CUSTOMER = 'change_request_created_for_customer'
    CHANGE_REQUEST_CREATED_FOR_HOST = 'change_request_created_for_host'
    CHANGE_REQUEST_DECLINED = 'change_request_declined'
    CHANGE_REQUEST_EXPIRED_FOR_CUSTOMER = 'change_request_expired_for_customer'
    CHANGE_REQUEST_EXPIRED_FOR_HOST = 'change_request_expired_for_host'
    DAY_OVERVIEW = 'day_overview'
    DIRECT_BOOKING_CREATED = 'direct_booking_created'
    EMAIL_TOKEN_GENERATED = 'email_token_generated'  # nosec
    FIRST_ORGANISATION_CREATED = 'first_organisation_created'
    FIRST_SPACE_CREATED = 'first_space_created'
    FIRST_VENUE_CREATED = 'first_venue_created'
    INVOICE_ON_PAYMENT = 'payment_invoice'
    INVOICE_ON_REFUND = 'refund_invoice'
    LOGIN_EMAIL_VERIFICATION = 'login_email_verification'
    LOGIN_SMS_VERIFICATION = 'login_sms_verification'
    OFFER_ACCEPTED = 'offer_accepted'
    ORDER_PAID = 'order_paid'
    ORGANISATION_BANNED = 'organisation_banned'
    ORGANISATION_RATING_CRITICAL = 'organisation_rating_critical'
    PAYOUT_CREDIT_NOTE = 'payout_credit_note'
    PAYOUT_DETAILS_SUBMITTED = 'payout_details_submitted'
    PAYOUT_FAILURE = 'payout_failure'
    PHONE_VERIFICATION = 'phone_verification'
    POST_PAYMENT_CONFIRMATION_FOR_HOST = 'post_payment_confirmation_for_host'
    POST_PAYMENT_OVERDUE = 'post_payment_overdue'
    POST_PAYMENT_OVERDUE_COMING = 'post_payment_overdue_coming'
    POST_PAYMENT_REQUEST_APPROVED = 'post_payment_request_approved'
    PROOF_OF_PAYMENT = 'proof_of_payment'
    PROSPECT_REQUEST_APPROVED_FOR_GUEST = 'prospect_request_approved_for_guest'
    PROSPECT_REQUEST_APPROVED_FOR_HOST = 'prospect_request_approved_for_host'
    PROSPECT_REQUEST_CREATED_FOR_CUSTOMER = (
        'prospect_request_created_for_customer'
    )
    PROSPECT_REQUEST_CREATED_FOR_HOST = 'prospect_request_created_for_host'
    PROSPECT_REQUEST_UNSUBSCRIBED_FOR_HOST = (
        'prospect_request_unsubscribed_for_host'
    )
    SIGNUP_EMAIL_VERIFICATION = 'signup_email_verification'
    SPACE_ACTIVATED = 'space_activated'
    SPACE_AGENDA_IS_NOT_SYNCHRONIZED = 'space_agenda_is_not_synchronized'
    TASK_QUEUE_INSERTED = 'task_queue_inserted'
    TEAM_MEMBER_INVITED = 'team_membership_invitation'
    UPDATE_LOCATION_DETAILS = 'update_location_details'
    UPDATE_ORGANISATION_DETAILS = 'update_organisation_details'
    UPDATE_PROFILE = 'update_profile'
    UPDATE_SPACE_DETAILS = 'update_space_details'
    USER_NOTIFICATIONS_COUNTER_CHANGED = 'user_notifications_counter_changed'
    WELCOME_EMAIL = 'welcome_email'


class EventStatuses(str, enum.Enum):
    """
    Event statuses
    """

    ACTIVE = 'ACTIVE'
    EXPIRED = 'EXPIRED'
    PERFORMED = 'PERFORMED'


class EmailRecordTypes(str, enum.Enum):
    """
    Webhook email record types
    """

    BOUNCE = 'Bounce'
    CLICK = 'Click'
    DELIVERY = 'Delivery'
    OPEN = 'Open'
    SPAM_COMPLAINT = 'SpamComplaint'
