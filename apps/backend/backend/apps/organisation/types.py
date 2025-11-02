"""
backend.apps.organisation.types
"""

import enum


class OrganisationTypes(str, enum.Enum):
    """
    Organisation types
    """

    PRIVATE = 'PRIVATE'
    PUBLIC = 'PUBLIC'


class VATTypes(enum.Enum):
    """
    VAT types
    """

    VAT_9 = 9
    VAT_21 = 21
    VAT_EXEMPT = 0
