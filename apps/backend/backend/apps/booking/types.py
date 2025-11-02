"""
backend.apps.booking.types
"""

import enum


class BookingStatusTypes(str, enum.Enum):
    """
    Status types for Booking
    """

    DRAFT = 'DRAFT'
    CANCELLED = 'CANCELLED'
    DECLINED = 'DECLINED'
    EXPIRED = 'EXPIRED'
    PAID = 'PAID'
    PASSED = 'PASSED'
    PAYMENT_PROCESSING = 'PAYMENT_PROCESSING'
    PENDING = 'PENDING'


class BookingTypes(str, enum.Enum):
    """
    Types of Booking
    """

    DIRECT = 'DIRECT'
    REQUEST = 'REQUEST'
    OFFER = 'OFFER'
