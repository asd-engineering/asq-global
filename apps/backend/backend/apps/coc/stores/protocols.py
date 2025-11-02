"""
backend.apps.coc.stores.protocol
"""

from typing import Optional, List

from pydantic.dataclasses import dataclass

from backend.apps.base.config import ArbitraryValidationConfig
from backend.apps.coc.models import CompanyModel, CoCModel


@dataclass(config=ArbitraryValidationConfig)
class CocDataProtocol:
    """
    Step-component output type
    """

    coc_data: Optional[CoCModel]


@dataclass(config=ArbitraryValidationConfig)
class MatchingKvKCompaniesProtocol:
    """
    Step-component output type
    """

    kvk_companies: List[CompanyModel]
