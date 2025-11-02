"""
backend.apps.organisation.validators.protocols
"""

from pydantic.dataclasses import dataclass


@dataclass
class ValidOrganisationProtocol:
    """
    Step-component output type
    """

    is_valid: bool
