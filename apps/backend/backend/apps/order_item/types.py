"""
backend.apps.order_item.types
"""

import enum


class OrderItemTypes(str, enum.Enum):
    """
    Types of Order Item
    """

    CONFIGURATION = 'CONFIGURATION'
    CUSTOM = 'CUSTOM'
    SERVICE = 'SERVICE'
    SPACE = 'SPACE'
    VENUE = 'VENUE'


class OrderItemStatuses(str, enum.Enum):
    """
    Statuses of Order Item
    """

    CANCELLED = 'CANCELLED'
    DECLINED = 'DECLINED'
    DRAFT = 'DRAFT'
    EXPIRED = 'EXPIRED'
    PAID = 'PAID'
    PAYMENT_PROCESSING = 'PAYMENT_PROCESSING'
    PENDING = 'PENDING'
    REFUNDED = 'REFUNDED'


ORDER_ITEM_TYPES = [field.value for field in OrderItemTypes]
ORDER_ITEM_STATUSES = [field.value for field in OrderItemStatuses]
