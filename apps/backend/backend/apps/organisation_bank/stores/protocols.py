"""
backend.apps.organisation_bank.stores.protocols
"""

from typing import Optional

from pydantic.dataclasses import dataclass

from backend.apps.organisation_bank.models import OrganisationBank


@dataclass
class SpecificOrganisationBankDataProtocol:
    """
    Step-component output data type
    """

    organisation_bank_info: Optional[OrganisationBank]
