"""
backend.apps.account_organisation.validators.protocols
"""

from pydantic.dataclasses import dataclass


@dataclass
class UniqueOwnershipProtocol:
    """
    Step-component output data type
    """

    is_allowed: bool
