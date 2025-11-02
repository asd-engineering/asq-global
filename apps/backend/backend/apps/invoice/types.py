"""
backend.apps.invoice.types
"""

import enum


class InvoiceTypes(str, enum.Enum):
    """
    Status types for Invoice
    """

    INVOICE = 'INVOICE'
    PAYOUT = 'PAYOUT'
    PROOF_OF_PAYMENT = 'PROOF_OF_PAYMENT'
    REFUND = 'REFUND'


class PayoutStatus(str, enum.Enum):
    """
    Status of the payouts.
    `FAILED` is the generalized status for all the failing payouts.
    """

    COMPLETED = 'COMPLETED'
    FAILED = 'FAILED'
    PENDING = 'PENDING'
    DUPLICATED_PAYOUT = 'DUPLICATED_PAYOUT'
    DUPLICATED_REQUEST = 'DUPLICATED_REQUEST'
    INVALID_HASH = 'INVALID_HASH'
    INVALID_PAYMENT = 'INVALID_PAYMENT'
