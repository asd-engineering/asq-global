"""
backend.apps.system_service.types
"""

import enum


class SystemServiceTypes(str, enum.Enum):
    """
    Types of the system services
    """

    FACILITY = 'FACILITY'
    CATERING = 'CATERING'
    HUMAN_RESOURCE = 'HUMAN_RESOURCE'


class OrderItemTypes(str, enum.Enum):
    """
    Types of the order items
    """

    ARRANGEMENT = 'ARRANGEMENT'
    PER_HOUR = 'PER_HOUR'
    PER_ITEM = 'PER_ITEM'
    PER_ITEM_OR_PER_HOUR = 'PER_ITEM_OR_PER_HOUR'
    PER_PERSON = 'PER_PERSON'
    STATIC = 'STATIC'


SERVICE_TYPES = [field.name for field in SystemServiceTypes]
ORDER_ITEM_TYPES = [field.name for field in OrderItemTypes]
