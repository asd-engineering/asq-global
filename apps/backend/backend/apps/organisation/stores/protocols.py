"""
backend.apps.organisation.stores.protocols
"""

from typing import Optional

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.organisation.models import OrganisationModel


@dataclass(config=ArbitraryValidationConfig)
class OrganisationProtocol:
    """
    Step-component output type
    """

    organisation: Optional[OrganisationModel]
