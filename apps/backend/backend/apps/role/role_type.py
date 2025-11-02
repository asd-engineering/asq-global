"""
backend.apps.role.role_type
"""

import enum


class RoleType(enum.Enum):
    """
    Role Types
    """

    OWNER = 'OWNER'
    FINANCE = 'FINANCE'
    VENUE_MANAGER = 'VENUE_MANAGER'
    CLEANER = 'CLEANER'
    KEY_MANAGER = 'KEY_MANAGER'
    SUPPORT = 'SUPPORT'


ROLE_TYPES = [field.value for field in RoleType]
