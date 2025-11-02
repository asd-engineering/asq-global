"""
backend.apps.booking_account.types
"""

import enum


class BookingAccountRelationTypes(str, enum.Enum):
    """
    Types of the Booking-Account relations
    """

    BOOKER = 'booker'
    PAYER = 'payer'
