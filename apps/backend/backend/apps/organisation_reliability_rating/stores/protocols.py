"""
backend.apps.organisation_reliability_rating.stores.protocol
"""

from typing import Optional

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.organisation_reliability_rating.models import (
    OrganisationRatingModel,
)


@dataclass(config=ArbitraryValidationConfig)
class OrganisationRatingProtocol:
    """
    Step-component output type
    """

    rating: Optional[OrganisationRatingModel]
