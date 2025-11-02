"""
backend.apps.analytics.types
"""

import enum


class AnalyticsEventType(str, enum.Enum):
    """
    Types of analytics event
    """

    BOOKING_STATUS_UPDATED = 'booking_status_updated'
    DRAFT_BOOKING_CREATED = 'draft_booking_created'
    ORGANISATION_CREATED = 'organisation_created'
    PAYOUT_READY = 'payout_ready'
    SPACE_CALENDAR_SYNCHRONIZED = 'space_calendar_synchronized'
    SPACE_CREATED = 'space_created'
    SPACE_DELETED = 'space_deleted'
    SPACE_VISIT_REQUESTED = 'space_visit_requested'
    USER_CREATED = 'user_created'
    VENUE_CREATED = 'venue_created'
    VENUE_DELETED = 'venue_deleted'
